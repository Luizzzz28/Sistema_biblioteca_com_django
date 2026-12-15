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