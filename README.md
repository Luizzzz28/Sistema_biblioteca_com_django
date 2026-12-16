# Sistema de Biblioteca

O Sistema de Biblioteca é uma aplicação web desenvolvida com Django para apoiar a organização de um acervo e as rotinas de empréstimo. A plataforma permite consultar livros e categorias, acompanhar a disponibilidade de exemplares, registrar empréstimos e devoluções e publicar avaliações dos leitores.

Além das funcionalidades voltadas aos leitores, o sistema oferece recursos para a equipe da biblioteca, como acompanhamento de empréstimos em atraso e relatórios do acervo. Também disponibiliza exportação de dados e uma API REST, permitindo que outras aplicações consultem e utilizem os recursos da biblioteca.

## Funcionalidades

### Para leitores

- Consultar o acervo com busca, filtros por características dos livros, ordenação e paginação.
- Ver detalhes dos livros, incluindo informações de disponibilidade.
- Registrar empréstimos e acompanhar os próprios empréstimos e devoluções.
- Avaliar livros com notas e comentários.
- Consultar o histórico pessoal de buscas.

### Para a equipe da biblioteca

- Acompanhar empréstimos em atraso e consultar os leitores associados a cada livro.
- Acessar relatórios sobre empréstimos, livros populares, leitores ativos e categorias.
- Exportar dados do acervo e relatórios em formatos como CSV, Excel e PDF.

### Integrações

- Disponibilizar uma API REST para livros, categorias e empréstimos.
- Consultar a documentação interativa da API e autenticar operações que exigem acesso.

## Banco de dados e models

O projeto utiliza SQLite 3 como banco de dados. A configuração do Django aponta para o arquivo `db.sqlite3` na raiz do projeto, e o acesso aos dados é feito pelo ORM do Django. As alterações na estrutura do banco são registradas pelas migrações da aplicação `catalog`.

Os models estão definidos em [`catalog/models.py`](catalog/models.py):

- `Category` organiza os livros por categoria.
- `Book` registra os dados do acervo, como título, autoria, ISBN, categoria e quantidade de cópias. A disponibilidade é calculada a partir das cópias totais e dos empréstimos ainda não devolvidos.
- `Loan` relaciona um livro a um leitor e guarda as datas do empréstimo, do prazo de devolução e da devolução efetiva.
- `SearchQuery` armazena as buscas e os filtros utilizados por cada leitor.
- `Review` guarda a nota e o comentário de um leitor sobre um livro. Cada leitor pode avaliar um mesmo livro uma única vez.

## Regras de negócio dos empréstimos

As regras para iniciar um empréstimo ficam em [`catalog/services.py`](catalog/services.py) e são reutilizadas pelas páginas do site e pela API. Antes de registrar o empréstimo, o serviço verifica se há cópias disponíveis e se o leitor já não possui aquele livro emprestado. Quando o empréstimo é permitido, o prazo de devolução é definido para 21 dias corridos. Se alguma regra impedir a operação, o serviço sinaliza o motivo por meio de `LoanError`.

O model `Loan` também fornece operações para identificar empréstimos ativos ou atrasados e registrar a devolução.

## Como rodar localmente (pelo próprio computador)

```bash
# 1. Ambiente virtual + dependências
python -m venv .venv
.venv\Scripts\Activate.ps1         # Para Windows (powershell)
source .venv/bin/activate          # Para Linux ou macOS (bash)
pip install -r requirements-dev.txt

# 2. Variáveis de ambiente (dev usa SQLite) - Opcional
Copy-Item .env.example .env        # Para Windows (powershell)
cp .env.example .env               # Para Linux ou macOS (bash)

# 3. Banco + superusuário (admin)
python manage.py migrate
python manage.py createsuperuser

# 4. Testes
python manage.py test
    #ou
coverage run manage.py test        # Para testes de cobertura (apenas para dev)
coverage report                    # Relatório dos testes

# 5. Rodar o servidor
python manage.py runserver         # http://127.0.0.1:8000/
```

## Rotas do servidor web

As páginas do catálogo são servidas a partir da raiz do site. Salvo as páginas de autenticação e cadastro, elas exigem que o usuário esteja conectado. A área identificada como equipe exige uma conta com a permissão `is_staff`.

| Caminho | Acesso | Descrição |
| --- | --- | --- |
| `/` | Usuário autenticado | Lista o acervo, com busca, filtros, ordenação e paginação. |
| `/busca-avancada/` | Usuário autenticado | Formulário de busca avançada. |
| `/historico/` | Usuário autenticado | Histórico das buscas do usuário atual. |
| `/exportar/<formato>/` | Usuário autenticado | Exporta os resultados atuais em `csv`, `xlsx` ou `pdf`. |
| `/api/sugestoes/?q=<texto>` | Usuário autenticado | Retorna sugestões de títulos e autores para o autocompletar. |
| `/livros/<id>/` | Usuário autenticado | Detalhes do livro e avaliações. |
| `/livros/<id>/emprestar/` | Usuário autenticado | Solicita o empréstimo do livro. |
| `/emprestimos/` | Usuário autenticado | Lista os empréstimos do próprio usuário. |
| `/emprestimos/<id>/devolver/` | Usuário autenticado | Registra a devolução de um empréstimo próprio. |
| `/livros/<id>/avaliar/` | Usuário autenticado que já pegou o livro emprestado | Cria ou atualiza a própria avaliação. |
| `/avaliacoes/<id>/excluir/` | Autor da avaliação | Exibe a confirmação e permite excluir a própria avaliação. |
| `/cadastro/` | Público | Cadastro de novos leitores. |
| `/login/` e `/logout/` | Público / usuário conectado | Entrar e sair da conta. |
| `/password-reset/` e `/password-reset/done/` | Público | Solicitação de redefinição de senha e confirmação do envio. |
| `/reset/<uid>/<token>/` e `/reset/done/` | Público | Definição da nova senha e confirmação da redefinição. |
| `/admin/` | Usuário autorizado pelo Django Admin | Administração dos dados e usuários. |
| `/equipe/atrasados/` | Equipe (`is_staff`) | Lista empréstimos em atraso. |
| `/equipe/livros/<id>/leitores/` | Equipe (`is_staff`) | Consulta quem está com o livro emprestado. |
| `/equipe/emprestimos/<id>/devolver/` | Equipe (`is_staff`) | Registra a devolução de um empréstimo. |
| `/equipe/relatorios/` | Equipe (`is_staff`) | Lista os relatórios disponíveis. |
| `/equipe/relatorios/<relatorio>/` | Equipe (`is_staff`) | Exibe um relatório. |
| `/equipe/relatorios/<relatorio>/<formato>/` | Equipe (`is_staff`) | Exporta um relatório em `csv`, `xlsx` ou `pdf`. |

Na listagem do acervo, os filtros podem ser enviados como parâmetros de consulta, por exemplo `/?q=machado&disponivel=1`. Há filtros por texto (`q`, `title`, `author`, `publisher`), categoria (`categoria`), idioma (`idioma`), intervalo de ano (`ano_min` e `ano_max`) e disponibilidade (`disponivel=1`). A ordenação é controlada por `ordenar` e a página por `page`.

## API REST

As rotas da API começam com `/api/` e usam JSON. Os endpoints de listagem são paginados, com 10 resultados por página. A raiz `/api/` lista os recursos; a documentação interativa fica em `/api/docs/` e o esquema OpenAPI em `/api/schema/`.

| Caminho | Métodos e acesso | Descrição |
| --- | --- | --- |
| `/api/livros/` | `GET` público; `POST` para equipe (`is_staff`) | Lista livros ou cadastra um novo livro. |
| `/api/livros/<id>/` | `GET` público; `PUT`, `PATCH` e `DELETE` para equipe (`is_staff`) | Consulta, altera ou exclui um livro. Livros com histórico de empréstimos não podem ser excluídos. |
| `/api/livros/<id>/emprestar/` | `POST`, usuário autenticado | Solicita empréstimo para o usuário autenticado. |
| `/api/categorias/` e `/api/categorias/<id>/` | `GET` público | Lista e consulta categorias; recurso somente leitura. |
| `/api/emprestimos/` e `/api/emprestimos/<id>/` | `GET`, usuário autenticado | Lista e consulta somente os empréstimos do próprio usuário. |
| `/api/emprestimos/<id>/devolver/` | `POST`, usuário autenticado | Registra a devolução de um empréstimo próprio. |
| `/api/token/` | `POST` | Troca usuário e senha por um token de autenticação. |

Para autenticar requisições com token, envie o cabeçalho `Authorization: Token <token>`. A API também aceita autenticação por sessão do Django. A listagem de livros utiliza os mesmos filtros de busca e ordenação do acervo web. Operações inválidas pelas regras do empréstimo ou pelo estado atual do recurso podem retornar `409 Conflict`.

## Contas e permissões

O cadastro público cria uma conta de leitor com nome de usuário, e-mail único e senha validada pelas regras do Django. Após o cadastro, o leitor já entra no sistema. O login e o logout usam as páginas de autenticação do Django.

Leitores autenticados podem consultar o acervo, gerenciar seus próprios empréstimos e avaliações e consultar seu histórico de buscas. Só é permitido avaliar um livro que já tenha sido emprestado pelo leitor; cada leitor pode manter uma avaliação por livro. Um leitor não pode consultar nem devolver empréstimos de outra pessoa.

As páginas de equipe verificam se a conta está marcada como `is_staff`. Na API, a leitura de livros é pública, mas criar, alterar ou excluir livros exige `is_staff`; empréstimos exigem autenticação e ficam restritos ao usuário autenticado. As categorias são somente leitura e públicas. O Django Admin aplica as próprias permissões de administração.

No ambiente de desenvolvimento, os e-mails de redefinição de senha são enviados ao console do servidor, conforme a configuração de e-mail do projeto.

## Estrutura do projeto

```text
.
├── catalog/          # Aplicação principal: models, páginas, API, regras e relatórios
│   ├── management/   # Comandos de gerenciamento do Django
│   └── migrations/   # Migrações do banco de dados
├── library/          # Configurações e URLs principais do projeto Django
├── templates/        # Templates HTML do site
├── static/           # CSS, JavaScript e imagens estáticas
├── media/            # Arquivos enviados, como capas de livros
├── manage.py         # Comandos de gerenciamento do Django
├── cliente_api.py    # Cliente de exemplo para consumir a API
├── requirements.txt  # Dependências da aplicação
├── requirements-dev.txt # Dependências adicionais de desenvolvimento
└── pyproject.toml    # Configuração de ferramentas de qualidade e cobertura
```

Dentro de `catalog/`, os arquivos são separados por responsabilidade: `models.py` define os dados; `views.py` e `urls.py` atendem o site; `api_views.py`, `api_urls.py` e `serializers.py` compõem a API; `services.py` concentra regras de empréstimo; e `reports.py` e `exporters.py` geram relatórios e exportações.
