"""Endereço do servidor configurável no aparelho (lógica pura).

Padrão/reserva é o modo local (http://127.0.0.1:5000, Flask no próprio
aparelho). Só um endereço HTTPS válido muda o destino do WebView; vazio
ou inválido volta para o local, para o app nunca ficar sem abrir.
"""
import os
import urllib.parse

URL_LOCAL = "http://127.0.0.1:5000"
ARQUIVO = "servidor.txt"


def caminho_padrao():
  pasta = os.environ.get(
      "ANDROID_PRIVATE", os.path.dirname(os.path.abspath(__file__))
  )
  return os.path.join(pasta, ARQUIVO)


def normalizar_url_servidor(texto):
  """'' = modo local. HTTPS válido volta normalizado; resto levanta erro."""
  valor = str(texto or "").strip()
  if not valor or valor.lower() in ("local", URL_LOCAL):
    return ""
  if "://" not in valor:
    valor = "https://" + valor
  partes = urllib.parse.urlsplit(valor)
  if partes.scheme != "https":
    raise ValueError(
        "Use um endereço https:// (o modo local é o único http permitido)."
    )
  if not partes.hostname:
    raise ValueError("Endereço sem nome do servidor. Confira e tente de novo.")
  if partes.username or partes.password:
    raise ValueError("Não coloque usuário/senha no endereço do servidor.")
  if partes.query or partes.fragment:
    raise ValueError("Endereço com ? ou # não é aceito. Use só o endereço base.")
  host = partes.hostname
  if ":" in host and not host.startswith("["):
    host = f"[{host}]"
  try:
    porta = partes.port
  except ValueError:
    raise ValueError("Porta inválida no endereço do servidor.")
  netloc = host + (f":{porta}" if porta else "")
  caminho = partes.path.rstrip("/")
  return urllib.parse.urlunsplit(("https", netloc, caminho, "", ""))


def ler_url_servidor(caminho=None):
  """Endereço guardado já validado; qualquer problema volta '' (local)."""
  caminho = caminho or caminho_padrao()
  try:
    with open(caminho, encoding="utf-8") as f:
      return normalizar_url_servidor(f.read())
  except (OSError, ValueError):
    return ""


def gravar_url_servidor(texto, caminho=None):
  """Grava validado ('' limpa e volta ao local). Devolve o que gravou."""
  caminho = caminho or caminho_padrao()
  url = normalizar_url_servidor(texto)
  with open(caminho, "w", encoding="utf-8") as f:
    f.write(url)
  return url


def url_destino(caminho=None):
  return ler_url_servidor(caminho) or URL_LOCAL
