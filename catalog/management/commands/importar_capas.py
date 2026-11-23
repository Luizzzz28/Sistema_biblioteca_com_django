from pathlib import Path

from PIL import Image, UnidentifiedImageError
from django.core.files import File
from django.core.management.base import BaseCommand, CommandError

from catalog.models import Book


IMAGE_EXTENSIONS = {".bmp", ".gif", ".jpeg", ".jpg", ".png", ".tif", ".tiff", ".webp"}


class Command(BaseCommand):
    help = "Importa capas de livros cujos arquivos tenham o ISBN como nome."

    def add_arguments(self, parser):
        parser.add_argument(
            "diretorio",
            type=Path,
            help="Pasta com imagens nomeadas pelo ISBN, por exemplo 9780000000001.jpg.",
        )

    def handle(self, *args, **options):
        diretorio = options["diretorio"]
        if not diretorio.is_dir():
            #Se a pasta não existir ou não for um diretório, lança um erro de comando
            raise CommandError(f"A pasta não existe ou não é um diretório: {diretorio}")

        arquivos = sorted(
            arquivo
            for arquivo in diretorio.iterdir()
            if arquivo.is_file() and arquivo.suffix.lower() in IMAGE_EXTENSIONS
        )
        if not arquivos:
            #Se não houver arquivos de imagem compatíveis, exibe um aviso e encerra o comando
            self.stdout.write(self.style.WARNING("Nenhuma imagem compatível foi encontrada na pasta."))
            return

        importadas = 0
        ignoradas = 0

        for caminho in arquivos:
            livro = Book.objects.filter(isbn=caminho.stem).first()
            if livro is None:
                #Exibe um aviso se não houver livro correspondente ao ISBN e ignora o arquivo
                self.stderr.write(self.style.WARNING(f"ISBN não encontrado para: {caminho.name}"))
                ignoradas += 1
                continue

            if livro.image:
                self.stderr.write(
                    #Exibe um aviso se o livro já tiver uma capa e ignora o arquivo
                    self.style.WARNING(f"O livro já tem capa; arquivo ignorado: {caminho.name}")
                )
                ignoradas += 1
                continue

            try:
                with caminho.open("rb") as arquivo:
                    with Image.open(arquivo) as imagem:
                        imagem.verify()
            except (OSError, UnidentifiedImageError, ValueError) as erro:
                #Exibe um aviso se o arquivo não for uma imagem válida e ignora o arquivo
                self.stderr.write(self.style.WARNING(f"Imagem inválida ({caminho.name}): {erro}"))
                ignoradas += 1
                continue

            with caminho.open("rb") as arquivo:
                livro.image.save(caminho.name, File(arquivo), save=True)

            #Exibe uma mensagem de sucesso para cada capa importada
            self.stdout.write(f"Capa importada: {livro.title} ({livro.isbn})")
            importadas += 1

        self.stdout.write(
            self.style.SUCCESS(
                #Exibe um resumo da importação ao final do processo
                f"Importação concluída: {importadas} capa(s) importada(s); "
                f"{ignoradas} arquivo(s) ignorado(s)."
            )
        )