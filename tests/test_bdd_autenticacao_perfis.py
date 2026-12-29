"""Testes TDD no padrão BDD (Dado / Quando / Então) para seleção de perfil, login e cadastro exclusivo pelo Diretor."""

from __future__ import annotations

import pytest
from bs4 import BeautifulSoup

from sao_lourenco_run.auth.repository import UserRepository
from sao_lourenco_run.auth.service import (
    AuthService,
    AuthValidationError,
    DirectorOnlyError,
    InvalidCredentialsError,
    ProfileMismatchError,
    ProfileRequiredError,
    classify_identifier,
    normalize_phone,
)
from sao_lourenco_run.config import AppConfig
from sao_lourenco_run.storage.database import Database
from sao_lourenco_run.web.app import create_app


@pytest.fixture()
def auth_service(tmp_path):
    """Fornece banco SQLite isolado e AuthService com diretor padrão configurado."""
    db = Database(tmp_path / "bdd_auth.db")
    db.initialize()
    repo = UserRepository(db)
    service = AuthService(repository=repo)
    service.ensure_default_director(
        name="Coordenação São Lourenço Run",
        username="diretor.slr",
        email="diretor@saolourencorun.org",
        phone="(35) 99999-0001",
        password="SenhaDiretor#2026",
    )
    return service


@pytest.fixture()
def client(tmp_path):
    """Fornece cliente HTTP Flask com banco isolado para cenários BDD de ponta a ponta."""
    config = AppConfig(
        db_path=tmp_path / "bdd_web.db",
        board_access_key="chave-diretoria-teste",
        board_email="diretoria@saolourencorun.org",
        email_mode="sandbox",
        director_username="diretor.slr",
        director_email="diretor@saolourencorun.org",
        director_phone="(35) 99999-0001",
        director_password="SenhaDiretor#2026",
    )
    app = create_app(config=config)
    app.config["TESTING"] = True
    with app.test_client() as test_client:
        yield test_client


def _login_diretor(client) -> dict[str, str]:
    resp = client.post(
        "/api/auth/login",
        json={
            "profile": "diretor",
            "identifier": "diretor@saolourencorun.org",
            "password": "SenhaDiretor#2026",
        },
    )
    assert resp.status_code == 200
    token = resp.get_json()["token"]
    return {"Authorization": f"Bearer {token}"}


class TestBddClassificacaoENormalizacaoIdentificador:
    """Cenários BDD para reconhecimento de nome de usuário, e-mail e telefone."""

    def test_dado_telefone_formatado_quando_normalizado_entao_mantem_apenas_digitos(self):
        # Dado um telefone brasileiro com máscara e espaços
        telefone_bruto = "(35) 99988-7766"

        # Quando o sistema normaliza o telefone
        normalizado = normalize_phone(telefone_bruto)

        # Então apenas os dígitos permanecem e o identificador é classificado como telefone
        assert normalizado == "35999887766"
        assert classify_identifier(telefone_bruto) == "telefone"

    def test_dado_email_ou_nome_usuario_quando_classificado_entao_identifica_tipo_correto(self):
        # Dado um endereço de e-mail e um nome de usuário
        email = "Maria.Silva@Exemplo.com"
        usuario = "maria.silva"

        # Quando o sistema classifica cada identificador
        tipo_email = classify_identifier(email)
        tipo_usuario = classify_identifier(usuario)

        # Então cada identificador recebe a classificação esperada
        assert tipo_email == "email"
        assert tipo_usuario == "nome_usuario"


class TestBddCadastroExclusivoPeloDiretor:
    """Cenários BDD garantindo que apenas o Diretor cadastra associados."""

    def test_dado_usuario_nao_diretor_quando_tenta_cadastrar_associado_entao_bloqueia(
        self, auth_service: AuthService
    ):
        # Dado que quem solicita o cadastro é um associado (ou não autenticado)
        for perfil_solicitante in ("", "associado"):
            # Quando tenta cadastrar uma conta de associado
            with pytest.raises(DirectorOnlyError) as exc_info:
                auth_service.register_associate_by_director(
                    actor_role=perfil_solicitante,
                    name="Tentativa Autocadastro",
                    username="auto.run",
                    email="auto@exemplo.com",
                    phone="(35) 98888-1111",
                    password="SenhaForte#1",
                )
            # Então o sistema recusa informando que apenas o Diretor pode cadastrar
            assert "diretor" in str(exc_info.value).lower()

    def test_dado_diretor_quando_cadastra_associado_entao_associado_entra_por_usuario_email_e_telefone(
        self, auth_service: AuthService
    ):
        # Dado que o Diretor cadastra um associado com usuário, e-mail, telefone e senha
        criado = auth_service.register_associate_by_director(
            actor_role="diretor",
            name="Ana Beatriz Souza",
            username="ana.corredora",
            email="ana@exemplo.com",
            phone="(35) 98877-6655",
            password="Corrida#123",
            pace_level="intermediario",
        )
        assert criado["role"] == "associado"

        # Quando a associada escolhe o perfil Associado e entra por usuário, e-mail ou telefone
        por_usuario = auth_service.authenticate("associado", "ana.corredora", "Corrida#123")
        por_email = auth_service.authenticate("associado", "ana@exemplo.com", "Corrida#123")
        por_telefone = auth_service.authenticate("associado", "35 98877-6655", "Corrida#123")

        # Então todas as três formas autenticam a mesma conta
        assert por_usuario["user"]["id"] == criado["id"]
        assert por_email["user"]["id"] == criado["id"]
        assert por_telefone["user"]["id"] == criado["id"]

    def test_dado_cadastro_com_dados_invalidos_pelo_diretor_quando_submete_entao_rejeita(
        self, auth_service: AuthService
    ):
        # Dado senha curta demais informada pelo diretor
        with pytest.raises(AuthValidationError):
            auth_service.register_associate_by_director(
                actor_role="diretor",
                name="João",
                username="joao.slr",
                email="joao@exemplo.com",
                phone="35999998888",
                password="123",
            )


class TestBddSelecaoPerfilELogin:
    """Cenários BDD para escolha obrigatória de perfil antes do login."""

    def test_dado_nenhum_perfil_escolhido_quando_tenta_login_entao_bloqueia_acesso(
        self, auth_service: AuthService
    ):
        # Dado que o usuário ainda não escolheu o perfil (diretor ou associado)
        perfil_selecionado = ""

        # Quando tenta autenticar informando usuário e senha válidos
        with pytest.raises(ProfileRequiredError) as exc_info:
            auth_service.authenticate(
                selected_profile=perfil_selecionado,
                identifier="diretor.slr",
                password="SenhaDiretor#2026",
            )

        # Então o sistema bloqueia e orienta escolher o perfil antes do login
        assert "perfil" in str(exc_info.value).lower()

    @pytest.mark.parametrize(
        "identificador_login",
        [
            "diretor.slr",
            "DIRETOR@saolourencorun.org",
            "(35) 99999-0001",
            "35999990001",
        ],
    )
    def test_dado_perfil_diretor_escolhido_quando_informa_usuario_email_ou_telefone_entao_autentica(
        self, auth_service: AuthService, identificador_login: str
    ):
        # Dado que o usuário escolheu o perfil Diretor antes do login
        perfil = "diretor"

        # Quando informa nome de usuário, e-mail ou telefone e a senha correta
        resultado = auth_service.authenticate(
            selected_profile=perfil,
            identifier=identificador_login,
            password="SenhaDiretor#2026",
        )

        # Então a autenticação é concluída com o perfil Diretor e sessão válida
        assert resultado["user"]["role"] == "diretor"
        assert resultado["user"]["username"] == "diretor.slr"
        assert resultado["token"]

    def test_dado_conta_associado_quando_escolhe_perfil_diretor_entao_recusa_por_perfil_incompativel(
        self, auth_service: AuthService
    ):
        # Dado um associado cadastrado pelo Diretor
        auth_service.register_associate_by_director(
            actor_role="diretor",
            name="Carlos Lima",
            username="carlos.run",
            email="carlos@exemplo.com",
            phone="35991234567",
            password="SenhaCarlos#1",
        )

        # Quando tenta entrar tendo escolhido o perfil Diretor
        with pytest.raises(ProfileMismatchError) as exc_info:
            auth_service.authenticate("diretor", "carlos.run", "SenhaCarlos#1")

        # Então o sistema recusa informando incompatibilidade de perfil
        assert "perfil" in str(exc_info.value).lower()

    def test_dado_senha_incorreta_quando_tenta_login_entao_retorna_erro_credenciais(
        self, auth_service: AuthService
    ):
        # Dado que o perfil Diretor foi escolhido
        # Quando informa uma senha incorreta
        with pytest.raises(InvalidCredentialsError):
            auth_service.authenticate("diretor", "diretor.slr", "SenhaErrada999")


class TestBddApiPermissoesEAcessibilidade:
    """Cenários BDD ponta a ponta na API HTTP e HTML acessível."""

    def test_dado_visitante_sem_autenticacao_quando_tenta_criar_conta_associado_entao_recebe_401(
        self, client
    ):
        # Dado um visitante não autenticado tentando se autocadastrar
        resp = client.post(
            "/api/auth/register",
            json={
                "name": "Visitante",
                "username": "visitante.run",
                "email": "visitante@exemplo.com",
                "phone": "(35) 99000-0000",
                "password": "SenhaForte#1",
            },
        )
        # Então a API recusa com 401 porque apenas o Diretor pode cadastrar
        assert resp.status_code == 401

    def test_dado_associado_cadastrado_pelo_diretor_quando_tenta_cadastrar_ou_publicar_entao_recebe_403(
        self, client
    ):
        # Dado que o Diretor autentica e cadastra a associada Fernanda
        director_headers = _login_diretor(client)
        resp_reg = client.post(
            "/api/auth/register",
            headers=director_headers,
            json={
                "name": "Fernanda Alves",
                "username": "fernanda.run",
                "email": "fernanda@exemplo.com",
                "phone": "(35) 99777-1122",
                "password": "SenhaForte#1",
                "pace_level": "avancado",
            },
        )
        assert resp_reg.status_code == 201

        # Quando Fernanda entra pelo perfil Associado usando o telefone
        resp_login = client.post(
            "/api/auth/login",
            json={
                "profile": "associado",
                "identifier": "35997771122",
                "password": "SenhaForte#1",
            },
        )
        assert resp_login.status_code == 200
        assoc_headers = {"Authorization": f"Bearer {resp_login.get_json()['token']}"}

        # Então ela consulta seu perfil e o mural, mas recebe 403 ao tentar cadastrar outro associado ou publicar
        assert client.get("/api/auth/me", headers=assoc_headers).status_code == 200
        assert client.get("/api/announcements", headers=assoc_headers).status_code == 200

        resp_cad_assoc = client.post(
            "/api/auth/register",
            headers=assoc_headers,
            json={
                "name": "Outro Corredor",
                "username": "outro.run",
                "email": "outro@exemplo.com",
                "phone": "(35) 99666-2233",
                "password": "SenhaForte#2",
            },
        )
        assert resp_cad_assoc.status_code == 403

        resp_pub = client.post(
            "/api/announcements",
            headers=assoc_headers,
            json={
                "title": "Tentativa não autorizada",
                "body": "Associado não deve publicar comunicado oficial.",
                "author": "Fernanda",
            },
        )
        assert resp_pub.status_code == 403
        assert client.get("/api/members", headers=assoc_headers).status_code == 403

    def test_dado_diretor_autenticado_quando_publica_comunicado_e_lista_associados_entao_tem_sucesso(
        self, client
    ):
        # Dado que o diretor escolheu o perfil Diretor e autenticou por e-mail
        headers = _login_diretor(client)

        # Quando publica um comunicado oficial usando o token de sessão de Diretor
        resp_pub = client.post(
            "/api/announcements",
            headers=headers,
            json={
                "title": "Treino de sábado no Parque das Águas",
                "body": "Concentração às 7h na entrada principal com alongamento.",
                "author": "Coordenação",
                "category": "treino",
            },
        )
        assert resp_pub.status_code == 201

        # E consulta a lista de associados
        assert client.get("/api/members", headers=headers).status_code == 200

        # E ao sair, o token é invalidado
        assert client.post("/api/auth/logout", headers=headers).status_code == 200
        assert client.get("/api/auth/me", headers=headers).status_code == 401

    def test_dado_visitante_ou_associado_quando_tenta_remover_usuario_entao_bloqueia(
        self, auth_service: AuthService, client
    ):
        # Dado um associado cadastrado pelo Diretor no serviço de domínio
        associado = auth_service.register_associate_by_director(
            actor_role="diretor",
            name="Bruno Costa",
            username="bruno.run",
            email="bruno@exemplo.com",
            phone="(35) 99555-1234",
            password="SenhaBruno#1",
        )

        # Quando quem solicita a remoção não é Diretor (sem perfil ou Associado)
        for perfil_solicitante in ("", "associado"):
            with pytest.raises(DirectorOnlyError):
                auth_service.remove_user_by_director(
                    actor_role=perfil_solicitante,
                    target_user_id=int(associado["id"]),
                )

        # E via API HTTP: Diretor cadastra um associado
        director_headers = _login_diretor(client)
        cad = client.post(
            "/api/auth/register",
            headers=director_headers,
            json={
                "name": "Marina Dias",
                "username": "marina.run",
                "email": "marina@exemplo.com",
                "phone": "(35) 99444-5678",
                "password": "SenhaMarina#1",
            },
        )
        assert cad.status_code == 201
        marina_id = cad.get_json()["user"]["id"]

        # Visitante sem login recebe 401
        assert client.delete(f"/api/auth/users/{marina_id}").status_code == 401

        # Associado autenticado recebe 403
        login_assoc = client.post(
            "/api/auth/login",
            json={
                "profile": "associado",
                "identifier": "marina.run",
                "password": "SenhaMarina#1",
            },
        )
        assoc_headers = {"Authorization": f"Bearer {login_assoc.get_json()['token']}"}
        resp_assoc_delete = client.delete(
            f"/api/auth/users/{marina_id}", headers=assoc_headers
        )
        assert resp_assoc_delete.status_code == 403

    def test_dado_diretor_autenticado_quando_remove_associado_entao_exclui_e_invalida_acesso(
        self, client
    ):
        # Dado que o Diretor entra e cadastra o associado Tiago
        director_headers = _login_diretor(client)
        cad = client.post(
            "/api/auth/register",
            headers=director_headers,
            json={
                "name": "Tiago Ribeiro",
                "username": "tiago.run",
                "email": "tiago@exemplo.com",
                "phone": "(35) 99333-4455",
                "password": "SenhaTiago#1",
            },
        )
        assert cad.status_code == 201
        tiago_id = cad.get_json()["user"]["id"]

        # Tiago faz login antes de ser removido
        login_tiago = client.post(
            "/api/auth/login",
            json={
                "profile": "associado",
                "identifier": "tiago.run",
                "password": "SenhaTiago#1",
            },
        )
        assert login_tiago.status_code == 200
        tiago_headers = {"Authorization": f"Bearer {login_tiago.get_json()['token']}"}

        # Quando o Diretor remove o associado Tiago
        resp_remove = client.delete(f"/api/auth/users/{tiago_id}", headers=director_headers)
        assert resp_remove.status_code == 200
        assert resp_remove.get_json()["removed_user"]["username"] == "tiago.run"

        # Então a sessão antiga do Tiago é invalidada e ele não consegue mais entrar
        assert client.get("/api/auth/me", headers=tiago_headers).status_code == 401
        tentativa_login = client.post(
            "/api/auth/login",
            json={
                "profile": "associado",
                "identifier": "tiago.run",
                "password": "SenhaTiago#1",
            },
        )
        assert tentativa_login.status_code == 401

        # E o único Diretor ativo não pode remover a própria conta antes de cadastrar outro diretor
        diretor_id = client.get("/api/auth/me", headers=director_headers).get_json()["user"]["id"]
        resp_self = client.delete(f"/api/auth/users/{diretor_id}", headers=director_headers)
        assert resp_self.status_code == 400

    def test_dado_dois_diretores_quando_diretor_sai_e_remove_propria_conta_entao_mantem_tudo_que_ele_fez(
        self, client
    ):
        # Dado que o Diretor 1 entra, publica um comunicado, cadastra um associado e cadastra o Diretor 2
        d1_headers = _login_diretor(client)

        resp_pub = client.post(
            "/api/announcements",
            headers=d1_headers,
            json={
                "title": "Calendário oficial do trimestre",
                "body": "Todos os treinos mantidos aos domingos às 7h.",
                "author": "Coordenação São Lourenço Run",
                "category": "aviso",
            },
        )
        assert resp_pub.status_code == 201

        resp_assoc = client.post(
            "/api/auth/register",
            headers=d1_headers,
            json={
                "name": "Patrícia Mendes",
                "username": "patricia.run",
                "email": "patricia@exemplo.com",
                "phone": "(35) 99222-3344",
                "password": "SenhaPatricia#1",
            },
        )
        assert resp_assoc.status_code == 201

        resp_d2 = client.post(
            "/api/auth/directors",
            headers=d1_headers,
            json={
                "name": "Roberto Silva Diretor",
                "username": "roberto.dir",
                "email": "roberto@saolourencorun.org",
                "phone": "(35) 99999-0010",
                "password": "SenhaDiretor2#2026",
            },
        )
        assert resp_d2.status_code == 201

        # Quando o Diretor 1 sai da diretoria e remove a própria conta
        resp_self_remove = client.delete("/api/auth/me", headers=d1_headers)
        assert resp_self_remove.status_code == 200

        # Então o Diretor 1 perde a sessão e não consegue mais entrar
        assert client.get("/api/auth/me", headers=d1_headers).status_code == 401
        assert (
            client.post(
                "/api/auth/login",
                json={
                    "profile": "diretor",
                    "identifier": "diretor.slr",
                    "password": "SenhaDiretor#2026",
                },
            ).status_code
            == 401
        )

        # Mas o Diretor 2 entra normalmente e tudo que o Diretor 1 fez antes de sair continua mantido
        d2_login = client.post(
            "/api/auth/login",
            json={
                "profile": "diretor",
                "identifier": "roberto.dir",
                "password": "SenhaDiretor2#2026",
            },
        )
        assert d2_login.status_code == 200
        d2_headers = {"Authorization": f"Bearer {d2_login.get_json()['token']}"}

        mural = client.get("/api/announcements").get_json()["announcements"]
        assert any(c["title"] == "Calendário oficial do trimestre" for c in mural)

        membros = client.get("/api/members", headers=d2_headers).get_json()["members"]
        assert any(m["email"] == "patricia@exemplo.com" for m in membros)

        # E a associada Patrícia cadastrada pelo ex-diretor continua entrando normalmente
        login_patricia = client.post(
            "/api/auth/login",
            json={
                "profile": "associado",
                "identifier": "patricia.run",
                "password": "SenhaPatricia#1",
            },
        )
        assert login_patricia.status_code == 200

    def test_dado_ex_diretor_que_nao_removeu_conta_quando_outro_diretor_remove_entao_exclui_e_preserva_historico(
        self, client
    ):
        # Dado que o Diretor 1 cadastra o Diretor 2, publica comunicado e não remove a própria conta ao sair
        d1_headers = _login_diretor(client)
        d1_id = client.get("/api/auth/me", headers=d1_headers).get_json()["user"]["id"]

        client.post(
            "/api/announcements",
            headers=d1_headers,
            json={
                "title": "Regulamento do grupo",
                "body": "Respeito ao ritmo de cada corredor em todos os treinos.",
                "author": "Diretor Anterior",
                "category": "geral",
            },
        )
        resp_d2 = client.post(
            "/api/auth/directors",
            headers=d1_headers,
            json={
                "name": "Clara Diretora",
                "username": "clara.dir",
                "email": "clara@saolourencorun.org",
                "phone": "(35) 99999-0020",
                "password": "SenhaClara#2026",
            },
        )
        assert resp_d2.status_code == 201

        # Quando a Diretora Clara entra e remove a conta do ex-diretor
        d2_login = client.post(
            "/api/auth/login",
            json={
                "profile": "diretor",
                "identifier": "clara.dir",
                "password": "SenhaClara#2026",
            },
        )
        d2_headers = {"Authorization": f"Bearer {d2_login.get_json()['token']}"}

        resp_remove_d1 = client.delete(f"/api/auth/users/{d1_id}", headers=d2_headers)
        assert resp_remove_d1.status_code == 200
        assert resp_remove_d1.get_json()["removed_user"]["username"] == "diretor.slr"

        # Então o ex-diretor perde o acesso imediatamente, mas seu comunicado continua preservado
        assert client.get("/api/auth/me", headers=d1_headers).status_code == 401
        mural = client.get("/api/announcements").get_json()["announcements"]
        assert any(c["title"] == "Regulamento do grupo" for c in mural)

    def test_dado_associado_autenticado_quando_tenta_remover_propria_conta_via_me_entao_recebe_403(
        self, client
    ):
        # Dado um associado cadastrado pelo Diretor
        d1_headers = _login_diretor(client)
        client.post(
            "/api/auth/register",
            headers=d1_headers,
            json={
                "name": "Diego Souza",
                "username": "diego.run",
                "email": "diego@exemplo.com",
                "phone": "(35) 99111-4455",
                "password": "SenhaDiego#1",
            },
        )
        login_assoc = client.post(
            "/api/auth/login",
            json={
                "profile": "associado",
                "identifier": "diego.run",
                "password": "SenhaDiego#1",
            },
        )
        assoc_headers = {"Authorization": f"Bearer {login_assoc.get_json()['token']}"}

        # Quando tenta remover a própria conta via DELETE /api/auth/me
        resp = client.delete("/api/auth/me", headers=assoc_headers)

        # Então é bloqueado com 403 porque somente Diretor remove contas
        assert resp.status_code == 403

    def test_dado_pagina_web_quando_carregada_entao_exibe_escolha_nativa_de_perfil_antes_do_login(
        self, client
    ):
        # Dado o carregamento da página principal
        response = client.get("/")
        assert response.status_code == 200
        soup = BeautifulSoup(response.data.decode("utf-8"), "html.parser")

        # Então existem controles nativos de escolha de perfil (radio dentro de fieldset/legend)
        fieldset = soup.find("fieldset", id="grupo-perfil-acesso")
        assert fieldset is not None
        assert fieldset.find("legend") is not None

        assert (
            soup.find("input", {"type": "radio", "name": "profile", "value": "diretor"})
            is not None
        )
        assert (
            soup.find("input", {"type": "radio", "name": "profile", "value": "associado"})
            is not None
        )

        # E o formulário de login possui campos com rótulo para usuário/e-mail/telefone e senha
        assert soup.find("input", id="login-identificador") is not None
        assert soup.find("input", id="login-senha") is not None
        assert soup.find("label", attrs={"for": "login-identificador"}) is not None
        assert soup.find("label", attrs={"for": "login-senha"}) is not None

    def test_dado_secao_ajuda_quando_carregada_entao_oferece_video_tutorial_legendas_e_transcricao(
        self, client
    ):
        # Dado o carregamento da página principal
        response = client.get("/")
        assert response.status_code == 200
        soup = BeautifulSoup(response.data.decode("utf-8"), "html.parser")

        # Então existe a seção Ajuda com player nativo HTML5 <video controls>, legendas VTT e transcrição
        secao_ajuda = soup.find("section", id="secao-ajuda")
        assert secao_ajuda is not None
        video = secao_ajuda.find("video", id="video-tutorial")
        assert video is not None
        assert video.has_attr("controls")
        source = video.find("source")
        assert source is not None
        assert "tutorial_sao_lourenco_run.mp4" in source.get("src", "")
        track = video.find("track", attrs={"kind": "captions", "srclang": "pt-BR"})
        assert track is not None
        assert secao_ajuda.find("details", id="transcricao-tutorial") is not None

        # E o arquivo de vídeo e as legendas são servidos com sucesso (HTTP 200)
        resp_video = client.get("/static/tutorial_sao_lourenco_run.mp4")
        assert resp_video.status_code == 200
        assert len(resp_video.data) > 10_000

        resp_vtt = client.get("/static/tutorial_sao_lourenco_run.vtt")
        assert resp_vtt.status_code == 200
        assert "WEBVTT" in resp_vtt.get_data(as_text=True)
