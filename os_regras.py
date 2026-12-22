"""Regras puras das ordens de serviço (sem preços/valores: uso interno)."""
from datetime import date, datetime

PRIORIDADES = ("BAIXA", "NORMAL", "ALTA", "URGENTE")
STATUS_ABERTOS = ("ABERTA", "EM ANDAMENTO")
SENHA_PADRAO = "12345"


def normalizar_prioridade(valor):
  v = str(valor or "").strip().upper()
  return v if v in PRIORIDADES else "NORMAL"


def normalizar_prazo(valor):
  """Aceita 'AAAA-MM-DD' válido; qualquer outra coisa vira '' (sem prazo)."""
  v = str(valor or "").strip()
  if not v:
    return ""
  try:
    return datetime.strptime(v, "%Y-%m-%d").strftime("%Y-%m-%d")
  except ValueError:
    return ""


def prazo_formatado(prazo):
  prazo = normalizar_prazo(prazo)
  if not prazo:
    return ""
  return datetime.strptime(prazo, "%Y-%m-%d").strftime("%d/%m/%Y")


def os_vencida(prazo, status, hoje=None):
  """Vencida = prazo passado e OS ainda não concluída."""
  prazo = normalizar_prazo(prazo)
  if not prazo or str(status or "").strip().upper() not in STATUS_ABERTOS:
    return False
  hoje = hoje or date.today()
  return datetime.strptime(prazo, "%Y-%m-%d").date() < hoje


def precisa_trocar_senha(senha_digitada, flag_trocar_senha=0):
  return bool(flag_trocar_senha) or str(senha_digitada or "") == SENHA_PADRAO


def senha_nova_valida(nova, confirmacao):
  nova = str(nova or "")
  if len(nova) < 6:
    return "A nova senha precisa ter pelo menos 6 caracteres."
  if nova == SENHA_PADRAO:
    return "Escolha uma senha diferente da padrão."
  if nova != str(confirmacao or ""):
    return "A confirmação não bate com a nova senha."
  return ""
