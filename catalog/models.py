from urllib.parse import urlencode
from django.conf import settings
from django.db import models
from django.db.models import F, Q
from django.db.models.functions import Cast
from django.utils import timezone


class Category(models.Model):
    """Gênero ou assunto de um livro (Romance, Tecnologia, História...)."""

    name = models.CharField("Nome", max_length=100, unique=True)  # não pode haver duas categorias iguais
    description = models.TextField("Descrição", blank=True)  # texto longo e opcional

    class Meta:
        ordering = ["name"]
        verbose_name = "Categoria"
        verbose_name_plural = "Categorias"

    def __str__(self):
        return self.name


class Book(models.Model):
    """Livro do acervo da biblioteca."""
    
    # Campos básicos
    title = models.CharField(max_length=255, verbose_name="Título")
    author = models.CharField(max_length=255, verbose_name="Autor")
    isbn = models.CharField(max_length=13, unique=True, verbose_name="ISBN")
    copies_total = models.PositiveIntegerField(default=1, verbose_name="Total de cópias")
    
    # Campo para upload de imagem (capa do livro)
    # blank=True: permite vazio no formulário
    # null=True: permite NULL no banco de dados
    # upload_to: subpasta onde as imagens serão salvas
    image = models.ImageField(
        upload_to='book_covers/', 
        blank=True, 
        null=True,
        verbose_name="Capa"
    )
    
    # Campos da Aula 4. Todos são opcionais para não quebrar os livros que já estavam cadastrados.
    # SET_NULL: se a categoria for apagada, o livro continua existindo, só que sem categoria.
    category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="books",  # permite fazer categoria.books.all()
        verbose_name="Categoria",
    )
    language = models.CharField("Idioma", max_length=50, blank=True)
    publisher = models.CharField("Editora", max_length=150, blank=True)
    edition_year = models.PositiveSmallIntegerField("Ano de edição", null=True, blank=True)

    created_at = models.DateTimeField("Cadastrado em", auto_now_add=True)  # preenchido sozinho na criação

    class Meta:
        ordering = ["title"]  # Ordena por título
        verbose_name = "Livro"
        verbose_name_plural = "Livros"

    def __str__(self):
        """Representação em texto do objeto."""
        return f"{self.title} — {self.author}"

    @property
    def copies_available(self):
        """Calcula quantas cópias estão disponíveis agora."""
        # Conta empréstimos ativos (returned_at é NULL)
        active_loans = self.loans.filter(returned_at__isnull=True).count()
        return max(self.copies_total - active_loans, 0)


class Loan(models.Model):
    """Empréstimo de um livro para um usuário."""
    
    # Relacionamentos (ForeignKey = chave estrangeira)
    book = models.ForeignKey(
        Book, 
        on_delete=models.CASCADE,  # Se livro for deletado, deleta empréstimos
        related_name="loans",  # Permite acessar book.loans
        verbose_name="Livro"
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,  # Modelo de usuário do Django
        on_delete=models.CASCADE,
        related_name="loans",
        verbose_name="Usuário"
    )
    
    # Datas
    borrowed_at = models.DateTimeField(auto_now_add=True, verbose_name="Emprestado em")
    due_date = models.DateField(verbose_name="Devolver até")
    returned_at = models.DateTimeField(null=True, blank=True, verbose_name="Devolvido em")

    class Meta:
        ordering = ["-borrowed_at"]  # Mais recentes primeiro (- = decrescente)
        verbose_name = "Empréstimo"
        verbose_name_plural = "Empréstimos"
        
        # Constraint: garante que due_date não seja antes de borrowed_at
        constraints = [
            models.CheckConstraint(
                condition=Q(due_date__gte=Cast(F("borrowed_at"), output_field=models.DateField())),
                name="loan_due_after_borrowed",
            ),
        ]

    def __str__(self):
        status = "devolvido" if self.returned_at else "emprestado"
        return f"{self.book.title} para {self.user.username} ({status})"

    @property
    def is_active(self):
        """Verifica se o empréstimo está ativo (não devolvido)."""
        return self.returned_at is None

    @property
    def is_overdue(self):
        """Verifica se o empréstimo está atrasado."""
        return self.is_active and timezone.localdate() > self.due_date

    def mark_returned(self):
        """Marca o empréstimo como devolvido."""
        if not self.returned_at:
            self.returned_at = timezone.now()
            self.save(update_fields=["returned_at"])


class SearchQuery(models.Model):
    """Uma busca feita por um usuário, guardada para o histórico."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="searches",  # permite fazer user.searches.all()
        verbose_name="Usuário",
    )
    q = models.CharField("Texto buscado", max_length=255, blank=True)
    # JSONField guarda um dicionário inteiro, ex.: {"q": "python", "categoria": "3"}.
    # default=dict (sem parênteses): cada busca nova recebe o seu próprio dicionário vazio.
    params = models.JSONField("Filtros usados", default=dict, blank=True)
    created_at = models.DateTimeField("Feita em", auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]  # buscas mais recentes primeiro
        verbose_name = "Busca"
        verbose_name_plural = "Buscas"

    def __str__(self):
        return f"{self.user} buscou “{self.q or '(só filtros)'}”"

    def as_querystring(self):
        """Transforma os filtros guardados de volta em texto de URL ('q=...&categoria=...')."""
        return urlencode(self.params)