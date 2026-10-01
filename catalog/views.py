from datetime import timedelta
from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.core.paginator import Paginator
from django.db.models import Count, Q, F
from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .models import Book, Loan


# ========== VIEWS PARA USUÁRIOS COMUNS ==========

@login_required
def book_list(request: HttpRequest) -> HttpResponse:
	"""Lista todos os livros e quantas cópias estão disponíveis.

	Funcionalidades:
	- annotate(active_loans=...): cria um campo calculado na consulta
	  para saber quantos empréstimos estão ativos por livro.
	- Busca textual por título, autor ou ISBN (parâmetro ?q=)
	- Filtro de disponibilidade (parâmetro ?disponivel=1)
	- Paginação personalizável: 20 itens por página ou todos (?mostrar=todos)
	"""
	# Base queryset: conta empréstimos ativos por livro e ordena por título
	qs = (
		Book.objects.all()
		.annotate(active_loans=Count("loans", filter=Q(loans__returned_at__isnull=True)))
		.order_by("title")
	)

	# 1) Busca textual (?q=termo)
	# Permite pesquisar por título, autor ou ISBN
	q = request.GET.get("q", "").strip()
	if q:
		qs = qs.filter(
			Q(title__icontains=q) | Q(author__icontains=q) | Q(isbn__icontains=q)
		)

	# 2) Filtro de disponibilidade (?disponivel=1)
	# Mostra apenas livros que têm cópias disponíveis
	disponivel_param = request.GET.get("disponivel")
	show_only_available = disponivel_param == "1"
	if show_only_available:
		# Filtra livros onde empréstimos ativos < cópias totais
		# F() permite comparar campos no banco sem trazer dados para memória
		qs = qs.filter(active_loans__lt=F("copies_total"))

	# 3) Paginação personalizável (?mostrar=todos ou ?mostrar=20)
	mostrar_param = request.GET.get("mostrar", "20")  # padrão: 20 itens
	
	if mostrar_param == "todos":
		# Mostrar todos os itens em uma única página
		page_obj = None
		books = qs
	else:
		# Paginação com 20 itens por página
		paginator = Paginator(qs, 20)
		page_number = request.GET.get("page")
		page_obj = paginator.get_page(page_number)
		books = page_obj.object_list

	# Contexto enviado ao template
	context = {
		"books": books,                              # lista de livros (da página atual ou todos)
		"page_obj": page_obj,                        # objeto de paginação (None se mostrar=todos)
		"q": q,                                      # termo de busca (para manter no formulário)
		"show_only_available": show_only_available,  # estado do checkbox
		"mostrar": mostrar_param,                    # opção de visualização selecionada
		"total_count": qs.count(),                   # total de resultados após filtros
	}
	
	return render(request, "catalog/book_list.html", context)

@login_required
def borrow_book(request, book_id):
    """Permite emprestar um livro."""
    if request.method != 'POST':
        return redirect('catalog:book_list')
    
    book = get_object_or_404(Book, pk=book_id)
    
    # Verifica se há cópias disponíveis
    if book.copies_available <= 0:
        messages.error(request, f"Não há cópias disponíveis de '{book.title}'.")
        return redirect('catalog:book_list')
    
    # Cria o empréstimo com prazo de 14 dias
    due_date = timezone.localdate() + timedelta(days=14)
    Loan.objects.create(
        book=book,
        user=request.user,
        due_date=due_date
    )
    
    messages.success(
        request, 
        f"Livro '{book.title}' emprestado com sucesso! Devolva até {due_date.strftime('%d/%m/%Y')}."
    )
    return redirect('catalog:book_list')


@login_required
def return_book(request, loan_id):
    """Permite devolver um livro."""
    if request.method != 'POST':
        return redirect('catalog:my_loans')
    
    loan = get_object_or_404(Loan, pk=loan_id)
    
    # Verifica se é o dono do empréstimo
    if loan.user != request.user:
        messages.error(request, "Você não pode devolver um empréstimo de outro usuário.")
        return redirect('catalog:my_loans')
    
    # Verifica se já foi devolvido
    if loan.returned_at:
        messages.warning(request, "Este livro já foi devolvido.")
        return redirect('catalog:my_loans')
    
    # Marca como devolvido
    loan.mark_returned()
    messages.success(request, f"Livro '{loan.book.title}' devolvido com sucesso!")
    return redirect('catalog:my_loans')


@login_required
def my_loans(request):
    """Lista todos os empréstimos do usuário logado."""
    loans = Loan.objects.filter(user=request.user).select_related('book')
    return render(request, 'catalog/my_loans.html', {'loans': loans})


# ========== VIEWS PARA ADMINISTRADORES (STAFF) ==========

def _is_staff(user):
    """Verifica se o usuário é staff (administrador)."""
    return user.is_staff


@login_required
@user_passes_test(_is_staff)
def admin_overdue_loans(request):
    """Lista todos os empréstimos atrasados."""
    today = timezone.localdate()
    loans = Loan.objects.filter(
        returned_at__isnull=True,  # Ainda não devolvidos
        due_date__lt=today  # Data de devolução passou
    ).select_related('book', 'user')
    
    return render(request, 'catalog/admin_overdue.html', {'loans': loans})


@login_required
@user_passes_test(_is_staff)
def admin_book_borrowers(request, book_id):
    """Mostra quem está com um livro específico."""
    book = get_object_or_404(Book, pk=book_id)
    active_loans = book.loans.filter(returned_at__isnull=True).select_related('user')
    
    return render(request, 'catalog/admin_book_borrowers.html', {
        'book': book,
        'active_loans': active_loans
    })


@login_required
@user_passes_test(_is_staff)
def admin_mark_returned(request, loan_id):
    """Permite admin marcar empréstimo como devolvido."""
    if request.method != 'POST':
        return redirect('catalog:admin_overdue_loans')
    
    loan = get_object_or_404(Loan, pk=loan_id)
    
    if loan.returned_at:
        messages.warning(request, "Este empréstimo já foi marcado como devolvido.")
    else:
        loan.mark_returned()
        messages.success(request, f"Empréstimo de '{loan.book.title}' marcado como devolvido.")
    
    return redirect('catalog:admin_overdue_loans')