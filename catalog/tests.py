from datetime import timedelta
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from django.contrib.auth.models import User
from django.core import mail  # caixa de saída de e-mails usada nos testes

from .models import Book, Category, Loan, Review, SearchQuery

def make_loan(book, user):
    return Loan.objects.create(
        book=book,
        user=user,
        due_date=timezone.localdate() + timedelta(days=7),
    )


User = get_user_model()

class LoanModelTests(TestCase):
    """Testes para o modelo Loan."""

    def setUp(self):
        """Prepara dados para os testes."""
        self.user = User.objects.create_user(username='testuser', password='testpass')
        self.book = Book.objects.create(
            title='Livro Teste',
            author='Autor Teste',
            isbn='1234567890123',
            copies_total=1
        )

    def test_overdue_logic(self):
        """Testa se empréstimo atrasado é detectado corretamente."""
        # Cria empréstimo com data passada
        loan = Loan.objects.create(
            book=self.book,
            user=self.user,
            due_date=timezone.localdate() - timedelta(days=1)
        )
        self.assertTrue(loan.is_overdue)
        self.assertTrue(loan.is_active)

    def test_mark_returned_sets_timestamp(self):
        """Testa se marcar como devolvido define timestamp."""
        loan = Loan.objects.create(
            book=self.book,
            user=self.user,
            due_date=timezone.localdate() + timedelta(days=7)
        )
        
        self.assertIsNone(loan.returned_at)
        loan.mark_returned()
        self.assertIsNotNone(loan.returned_at)
        self.assertFalse(loan.is_active)

    def test_copies_available_counts_active_loans(self):
        """Testa cálculo de cópias disponíveis."""
        # Inicialmente tem 1 cópia disponível
        self.assertEqual(self.book.copies_available, 1)
        
        # Empresta o livro
        Loan.objects.create(
            book=self.book,
            user=self.user,
            due_date=timezone.localdate() + timedelta(days=7)
        )
        
        # Agora tem 0 cópias disponíveis
        self.assertEqual(self.book.copies_available, 0)


class AuthViewsTests(TestCase):
    """Testes para views de autenticação."""

    def test_logout_requires_post_and_redirects(self):
        """Testa se logout requer POST e redireciona."""
        user = User.objects.create_user(username='testuser', password='testpass')
        self.client.login(username='testuser', password='testpass')
        
        # POST deve funcionar
        response = self.client.post(reverse('logout'))
        self.assertEqual(response.status_code, 302)  # Redirect
        
        # GET não deve funcionar (Django 5.x)
        self.client.login(username='testuser', password='testpass')
        response = self.client.get(reverse('logout'))
        self.assertEqual(response.status_code, 405)  # Method Not Allowed


class CatalogFiltersTests(TestCase):
    """Testes da Aula 4: filtros, ordenação, histórico e exportação."""

    def setUp(self):
        self.user = User.objects.create_user("maria", password="senha-forte-123")
        self.client.force_login(self.user)
        romance = Category.objects.create(name="Romance")
        tecnologia = Category.objects.create(name="Tecnologia")
        Book.objects.create(title="Dom Casmurro", author="Machado de Assis", isbn="1111111111111",
                            category=romance, language="Português", edition_year=1899)
        Book.objects.create(title="Python Fluente", author="Luciano Ramalho", isbn="2222222222222",
                            category=tecnologia, language="Português", edition_year=2015)
        Book.objects.create(title="Pride and Prejudice", author="Jane Austen", isbn="3333333333333",
                            category=romance, language="Inglês", edition_year=1813)
        self.romance = romance

    def titles(self, response):
        """Títulos que apareceram na página, na ordem em que apareceram."""
        return [book.title for book in response.context["page_obj"]]

    def test_filtro_por_categoria(self):
        response = self.client.get(reverse("catalog:book_list"), {"categoria": self.romance.id})
        self.assertEqual(self.titles(response), ["Dom Casmurro", "Pride and Prejudice"])

    def test_filtro_por_idioma_e_ano(self):
        # "português" em minúsculas: o filtro __iexact ignora maiúsculas
        response = self.client.get(reverse("catalog:book_list"), {"idioma": "português", "ano_min": "1900"})
        self.assertEqual(self.titles(response), ["Python Fluente"])

    def test_ordenar_por_edicao_mais_recente(self):
        response = self.client.get(reverse("catalog:book_list"), {"ordenar": "recent"})
        self.assertEqual(self.titles(response), ["Python Fluente", "Dom Casmurro", "Pride and Prejudice"])

    def test_busca_entra_no_historico(self):
        self.client.get(reverse("catalog:book_list"), {"q": "python"})
        busca = SearchQuery.objects.get(user=self.user)  # get falharia se não houvesse exatamente uma
        self.assertEqual(busca.q, "python")

    def test_abrir_a_lista_sem_filtros_nao_gera_historico(self):
        self.client.get(reverse("catalog:book_list"))
        self.assertEqual(SearchQuery.objects.count(), 0)

    def test_exportar_csv_respeita_os_filtros(self):
        response = self.client.get(reverse("catalog:export_books", args=["csv"]), {"q": "python"})
        conteudo = response.content.decode("utf-8")  # bytes -> texto
        self.assertEqual(response["Content-Type"], "text/csv; charset=utf-8")
        self.assertIn("Python Fluente", conteudo)
        self.assertNotIn("Dom Casmurro", conteudo)

    def test_exportar_excel(self):
        response = self.client.get(reverse("catalog:export_books", args=["xlsx"]))
        self.assertEqual(response.status_code, 200)
        # Todo arquivo .xlsx é, por dentro, um arquivo ZIP, e arquivos ZIP começam com "PK"
        self.assertTrue(response.content.startswith(b"PK"))

    def test_sugestoes_devolvem_json(self):
        response = self.client.get(reverse("catalog:book_suggestions"), {"q": "mach"})
        self.assertEqual(response.json(), {"suggestions": ["Machado de Assis"]})


class AccountTests(TestCase):
    """Testes da Aula 5: cadastro e recuperação de senha."""

    def test_cadastro_cria_usuario_e_ja_entra(self):
        # Os nomes password1 e password2 são os campos de senha do UserCreationForm
        response = self.client.post(reverse("catalog:signup"), {
            "username": "ana",
            "email": "ana@exemplo.com",
            "password1": "uma-senha-bem-forte-42",
            "password2": "uma-senha-bem-forte-42",
        })
        self.assertRedirects(response, reverse("catalog:book_list"))
        self.assertTrue(User.objects.filter(username="ana").exists())
        # Já está logada: a lista de livros abre direto (200) em vez de mandar para o login
        self.assertEqual(self.client.get(reverse("catalog:book_list")).status_code, 200)

    def test_cadastro_recusa_email_repetido(self):
        User.objects.create_user("ana", email="ana@exemplo.com", password="x")
        response = self.client.post(reverse("catalog:signup"), {
            "username": "ana2",
            "email": "ANA@exemplo.com",  # mesmo e-mail, com letras maiúsculas
            "password1": "uma-senha-bem-forte-42",
            "password2": "uma-senha-bem-forte-42",
        })
        self.assertContains(response, "Já existe uma conta com este e-mail.")

    def test_recuperar_senha_envia_email(self):
        User.objects.create_user("ana", email="ana@exemplo.com", password="x")
        self.client.post(reverse("password_reset"), {"email": "ana@exemplo.com"})
        # Nos testes o Django não envia e-mails de verdade: eles ficam guardados em mail.outbox
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("ana@exemplo.com", mail.outbox[0].to)


class ReviewTests(TestCase):
    """Testes da Aula 5: página do livro e avaliações."""

    def setUp(self):
        self.maria = User.objects.create_user("maria", password="senha-forte-123")
        self.joao = User.objects.create_user("joao", password="senha-forte-123")
        self.book = Book.objects.create(title="Dom Casmurro", author="Machado de Assis", isbn="9788535910663")
        self.url = reverse("catalog:review_book", args=[self.book.id])

    def test_so_avalia_quem_ja_pegou_emprestado(self):
        self.client.force_login(self.maria)  # Maria nunca pegou o livro
        self.client.post(self.url, {"rating": 5, "comment": "Ótimo"})
        self.assertEqual(Review.objects.count(), 0)

    def test_avaliar_e_depois_editar_mantem_uma_avaliacao(self):
        make_loan(self.book, self.maria)
        self.client.force_login(self.maria)
        self.client.post(self.url, {"rating": 3, "comment": "Bom"})
        self.client.post(self.url, {"rating": 5, "comment": "Mudei de ideia: ótimo!"})
        review = Review.objects.get()  # get() sem filtro: falha se houver mais de uma avaliação
        self.assertEqual(review.rating, 5)

    def test_nota_fora_de_1_a_5_e_recusada(self):
        make_loan(self.book, self.maria)
        self.client.force_login(self.maria)
        response = self.client.post(self.url, {"rating": 9})
        self.assertEqual(response.status_code, 200)  # a página volta mostrando o erro
        self.assertEqual(Review.objects.count(), 0)

    def test_pagina_do_livro_mostra_a_media(self):
        Review.objects.create(book=self.book, user=self.maria, rating=5)
        Review.objects.create(book=self.book, user=self.joao, rating=4)
        self.client.force_login(self.maria)
        response = self.client.get(reverse("catalog:book_detail", args=[self.book.id]))
        self.assertContains(response, "4,5")  # média de 5 e 4, com vírgula (pt-br)
        self.assertContains(response, "2 avaliações")

    def test_nao_apaga_avaliacao_de_outra_pessoa(self):
        review = Review.objects.create(book=self.book, user=self.joao, rating=4)
        self.client.force_login(self.maria)
        response = self.client.post(reverse("catalog:delete_review", args=[review.id]))
        self.assertEqual(response.status_code, 404)
        self.assertTrue(Review.objects.filter(pk=review.pk).exists())  # continua lá