# Sistema AEE

Aplicação web em Django para apoiar o **Atendimento Educacional Especializado (AEE)**, contemplando cadastro e gestão de estudantes e o fluxo completo de elaboração, análise, aprovação, devolução e versionamento do **Plano Educacional Individualizado (PEI)**.

## Aplicação em produção

* **URL:** https://projeto-aee.onrender.com
* **Repositório:** https://github.com/h3m5t/projeto-aee

> **Aviso (hospedagem gratuita):** no plano gratuito do Render, a aplicação entra em repouso após períodos de inatividade; o primeiro acesso pode levar cerca de 50 segundos ou mais para responder.

## Credenciais de teste

Os usuários de teste são criados pelo comando `python manage.py popular_dados` e autenticam pela rota **`/login/`** (eles não possuem permissão de acesso ao `/admin/`).

| Usuário | Senha | Grupo | Perfil / Acesso principal |
| :--- | :--- | :--- | :--- |
| `aee1` | `prova123` | `equipe_aee` | Gerencia estudantes; cria, edita, envia PEIs para análise e abre novas versões |
| `coord1` | `prova123` | `coordenacao_aee` | Visualiza PEIs; aprova ou devolve PEIs em análise com justificativa |
| `prof1` | `prova123` | `docente` | Docente vinculado ao estudante `20261014010001` (sem acesso às áreas restritas) |
| `prof2` | `prova123` | `docente` | Docente sem vínculos iniciais (sem acesso às áreas restritas) |

## Funcionalidades implementadas

### Autenticação e controle de acesso
* Login e logout integrados com proteção CSRF.
* Restrição de acesso por grupos (`equipe_aee`, `coordenacao_aee` e `docente`) via decorators nas views.
* Página personalizada **`403.html`** exibida quando um usuário tenta acessar uma área sem permissão.

### Gestão de estudantes (restrita à `equipe_aee`)
* Cadastro com validação de matrícula (exatamente 14 dígitos numéricos, chave primária), data de nascimento (não permite data futura), curso, necessidade educacional específica e vínculo opcional com docentes.
* Edição de dados com matrícula bloqueada após o cadastro.
* Listagem paginada (10 registros por página), com busca por nome ou matrícula, filtro por necessidade e filtro de status (`ativos`, `inativos` e `todos`).
* Inativação e reativação lógica, preservando os registros no banco.

### Fluxo de aprovação e versionamento do PEI (`HU02`)
* Acesso à listagem e ao detalhe para `equipe_aee` e `coordenacao_aee`.
* **Criação (`equipe_aee`):** todo PEI nasce na situação **`rascunho`**, versão **`1`**. Não é permitido cadastrar um segundo PEI para o mesmo estudante e período.
* **Envio para análise (`equipe_aee`):** apenas PEIs em `rascunho` ou `devolvido` podem ser enviados para `em_analise`.
* **Análise (`coordenacao_aee`):** apenas a coordenação pode alterar de `em_analise` para `aprovado` ou `devolvido`.
* **Devolução com justificativa obrigatória:** tanto no formulário quanto no modelo (`HistoricoPEI`), devolver um PEI exige justificativa preenchida, exibida na tela de detalhe para a equipe.
* **Imutabilidade de PEI aprovado:** PEIs com situação `aprovado` ficam bloqueados contra edição e exclusão no modelo (`clean()`, `save()` e `delete()`) e em modo somente leitura no Django Admin.
* **Versionamento:** a ação **Nova versão** (`equipe_aee`, disponível apenas a partir de um PEI aprovado sem outra versão aberta) cria um novo registro em `rascunho` com a versão seguinte (`v2`, `v3`, ...), copiando objetivos e adaptações e preservando a versão anterior.
* **Histórico de transições:** cada mudança de situação é gravada em `HistoricoPEI` com situação anterior, situação nova, usuário, data/hora e justificativa.
* **Filtros e paginação:** listagem paginada (10 por página) com busca por estudante, matrícula ou período e filtro por situação.

### Outros modelos estruturados
* **`Acompanhamento`:** modelado no banco, populado com registros iniciais e registrado no Django Admin.

## Regras de integridade no banco de dados

O modelo `PEI` possui duas restrições (`UniqueConstraint`):
* `unique_pei_estudante_periodo_versao`: impede duplicar a combinação `(estudante, período, versão)`.
* `unique_pei_aberto_estudante_periodo`: impede manter mais de um PEI não aprovado simultaneamente para o mesmo `(estudante, período)`.

As transições de situação e a criação de nova versão executam dentro de `transaction.atomic()` com `select_for_update()`.

## Tecnologias utilizadas

* **Backend:** Python e Django
* **Frontend:** HTML e Bootstrap 5.3.3
* **Banco de dados:** SQLite (desenvolvimento local) e PostgreSQL (produção)
* **Arquivos estáticos em produção:** WhiteNoise (`collectstatic`)
* **Hospedagem:** Render

## Principais rotas

| Rota | Descrição | Acesso |
| :--- | :--- | :--- |
| `/` | Painel inicial com informações do usuário e grupo | Autenticado |
| `/login/` | Tela de autenticação | Público |
| `/estudantes/` | Listagem, busca, filtro e paginação de estudantes | `equipe_aee` |
| `/estudantes/novo/` | Cadastro de estudante | `equipe_aee` |
| `/estudantes/<matricula>/editar/` | Edição de estudante | `equipe_aee` |
| `/estudantes/<matricula>/inativar/` | Inativação lógica (POST) | `equipe_aee` |
| `/estudantes/<matricula>/reativar/` | Reativação lógica (POST) | `equipe_aee` |
| `/peis/` | Listagem, busca, filtro e paginação de PEIs | `equipe_aee` / `coordenacao_aee` |
| `/peis/novo/` | Criação de PEI (nasce em rascunho, v1) | `equipe_aee` |
| `/peis/<id>/` | Detalhe, versões, histórico e ações conforme perfil | `equipe_aee` / `coordenacao_aee` |
| `/peis/<id>/editar/` | Edição de PEI em rascunho ou devolvido | `equipe_aee` |
| `/peis/<id>/enviar/` | Envio para análise (POST) | `equipe_aee` |
| `/peis/<id>/aprovar/` | Aprovação do PEI em análise (POST) | `coordenacao_aee` |
| `/peis/<id>/devolver/` | Devolução com justificativa obrigatória (POST) | `coordenacao_aee` |
| `/peis/<id>/nova-versao/` | Criação de nova versão em rascunho (POST) | `equipe_aee` |
| `/admin/` | Painel administrativo do Django | Superusuário / staff |

## Como executar localmente

1. **Clone o repositório e acesse a pasta:**
   ```bash
   git clone [https://github.com/h3m5t/projeto-aee.git](https://github.com/h3m5t/projeto-aee.git)
   cd projeto-aee
   ```

2. **Crie e ative o ambiente virtual:**
   ```bash
   python -m venv venv
   ```
   * Linux / macOS:
     ```bash
     source venv/bin/activate
     ```
   * Windows (CMD):
     ```bash
     venv\Scripts\activate
     ```

3. **Instale as dependências:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Aplique as migrações:**
   ```bash
   python manage.py migrate
   ```

5. **Popule os dados iniciais (comando idempotente):**
   ```bash
   python manage.py popular_dados
   ```
   Esse comando cria/atualiza:
   * **3 grupos:** `equipe_aee`, `coordenacao_aee` e `docente`
   * **4 usuários:** `aee1`, `coord1`, `prof1` e `prof2` (senha: `prova123`)
   * **12 estudantes:** 11 ativos e 1 inativo (`prof1` vinculado apenas a `20261014010001`)
   * **4 PEIs** (período `2026.1`, v1): 1 `aprovado`, 1 `em_analise`, 1 `rascunho` e 1 `devolvido`, com respectivos históricos
   * **2 registros** de acompanhamento

6. **(Opcional) Crie um superusuário para acessar `/admin/`:**
   ```bash
   python manage.py createsuperuser
   ```

7. **Inicie o servidor de desenvolvimento:**
   ```bash
   python manage.py runserver
   ```
   Acesse `http://127.0.0.1:8000/`.

## Estrutura resumida

```text
projeto-aee/
├── aee/
│   ├── management/
│   │   └── commands/
│   │       └── popular_dados.py
│   ├── migrations/
│   ├── templates/
│   │   ├── aee/
│   │   │   ├── base.html
│   │   │   ├── inicio.html
│   │   │   ├── estudante_lista.html
│   │   │   ├── estudante_form.html
│   │   │   ├── pei_lista.html
│   │   │   ├── pei_form.html
│   │   │   └── pei_detalhe.html
│   │   ├── registration/
│   │   │   └── login.html
│   │   └── 403.html
│   ├── admin.py
│   ├── forms.py
│   ├── models.py
│   ├── urls.py
│   └── views.py
├── principal/
├── manage.py
├── .gitignore
└── README.md
```