"""Regras puras das ordens de serviço (sem preços/valores: uso interno)."""
from datetime import date, datetime
import unicodedata

PRIORIDADES = ("BAIXA", "NORMAL", "ALTA", "URGENTE")
STATUS_ABERTOS = ("ABERTA", "EM ANDAMENTO")
STATUS_TODOS = ("ABERTA", "EM ANDAMENTO", "CONCLUÍDA")
# Filtros de status aceitos na lista: "abertas" junta ABERTA+EM ANDAMENTO.
FILTROS_STATUS = ("todas", "abertas", "aberta", "em_andamento", "concluida")
SEM_TECNICO = "__sem_tecnico__"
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


def fotos_antes_depois(ordem):
  """Fotos do defeito (antes) e do serviço concluído (depois) de uma OS.

  ``mostrar`` indica se vale exibir o bloco antes/depois: só quando há
  alguma foto. ``lado_a_lado`` é verdade quando as duas fotos existem ou
  a OS já foi concluída (aí o lado que falta mostra "sem foto").
  """
  o = _dict(ordem)
  antes = str(o.get("foto_problema") or "").strip()
  depois = str(o.get("foto_concluido") or "").strip()
  concluida = str(o.get("status") or "").strip().upper() == "CONCLUÍDA"
  return {
      "antes": antes,
      "depois": depois,
      "tem_antes": bool(antes),
      "tem_depois": bool(depois),
      "mostrar": bool(antes or depois),
      "lado_a_lado": bool((antes and depois) or (concluida and (antes or depois))),
  }


# Janela do aviso de preventiva na tela inicial, em dias.
DIAS_AVISO_PREVENTIVA = 7


def preventivas_vencendo(preventivas, hoje=None, dias=DIAS_AVISO_PREVENTIVA):
  """Preventivas ativas vencidas ou vencendo dentro da janela de aviso.

  Devolve lista ordenada pela data mais próxima, cada item com
  ``dias_restantes`` (negativo = atrasada), ``situacao``
  (atrasada/hoje/proxima), ``rotulo`` pronto para a tela e
  ``data_formatada``. Data inválida ou rotina inativa ficam de fora.
  """
  hoje = hoje or date.today()
  try:
    janela = max(0, int(dias))
  except (TypeError, ValueError):
    janela = DIAS_AVISO_PREVENTIVA
  resultado = []
  for linha in preventivas or []:
    p = _dict(linha)
    if p.get("ativo") in (0, False, "0"):
      continue
    data_txt = normalizar_prazo(p.get("proxima_data"))
    if not data_txt:
      continue
    data = datetime.strptime(data_txt, "%Y-%m-%d").date()
    restantes = (data - hoje).days
    if restantes > janela:
      continue
    if restantes < 0:
      situacao = "atrasada"
      rotulo = (
          "Atrasada há 1 dia" if restantes == -1
          else f"Atrasada há {-restantes} dias"
      )
    elif restantes == 0:
      situacao = "hoje"
      rotulo = "Vence hoje"
    elif restantes == 1:
      situacao = "proxima"
      rotulo = "Vence amanhã"
    else:
      situacao = "proxima"
      rotulo = f"Vence em {restantes} dias"
    item = dict(p)
    item.update({
        "proxima_data": data_txt,
        "data_formatada": prazo_formatado(data_txt),
        "dias_restantes": restantes,
        "situacao": situacao,
        "rotulo": rotulo,
    })
    resultado.append(item)
  resultado.sort(key=lambda i: (i["dias_restantes"], normalizar_texto(
      i.get("equipamento"))))
  return resultado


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


def _dict(linha):
  if linha is None:
    return {}
  if isinstance(linha, dict):
    return dict(linha)
  try:
    return {chave: linha[chave] for chave in linha.keys()}
  except Exception:
    return {}


def normalizar_texto(valor):
  """Minúsculas sem acento, para buscar 'concluida' e achar 'CONCLUÍDA'."""
  texto = unicodedata.normalize("NFKD", str(valor or ""))
  sem_acento = "".join(c for c in texto if not unicodedata.combining(c))
  return " ".join(sem_acento.lower().split())


def normalizar_filtro_status(valor):
  v = normalizar_texto(valor).replace(" ", "_")
  return v if v in FILTROS_STATUS else "todas"


def _status_passa(status_os, filtro):
  status = str(status_os or "").strip().upper()
  if filtro == "todas":
    return True
  if filtro == "abertas":
    return status in STATUS_ABERTOS
  if filtro == "aberta":
    return status == "ABERTA"
  if filtro == "em_andamento":
    return status == "EM ANDAMENTO"
  if filtro == "concluida":
    return status == "CONCLUÍDA"
  return True


def tecnicos_das_ordens(ordens):
  """Nomes de técnico/operador presentes na lista, ordenados."""
  nomes = {
      str(_dict(o).get("operador") or "").strip()
      for o in (ordens or [])
  }
  return sorted((n for n in nomes if n), key=normalizar_texto)


def filtrar_ordens(ordens, texto="", status="todas", prioridade="",
                   operador="", somente_vencidas=False, hoje=None):
  """Aplica busca e filtros da lista de OS, sem mudar a ordem recebida."""
  busca = normalizar_texto(texto)
  filtro_status = normalizar_filtro_status(status)
  filtro_prioridade = str(prioridade or "").strip().upper()
  if filtro_prioridade not in PRIORIDADES:
    filtro_prioridade = ""
  filtro_operador = str(operador or "").strip()

  resultado = []
  for linha in ordens or []:
    o = _dict(linha)
    if not _status_passa(o.get("status"), filtro_status):
      continue
    if filtro_prioridade and (
        normalizar_prioridade(o.get("prioridade")) != filtro_prioridade
    ):
      continue
    nome_operador = str(o.get("operador") or "").strip()
    if filtro_operador == SEM_TECNICO:
      if nome_operador:
        continue
    elif filtro_operador and (
        normalizar_texto(nome_operador) != normalizar_texto(filtro_operador)
    ):
      continue
    if somente_vencidas and not os_vencida(
        o.get("prazo"), o.get("status"), hoje
    ):
      continue
    if busca:
      campos = " ".join(
          str(o.get(campo) or "")
          for campo in (
              "id", "equipamento", "solicitante", "operador", "problema",
              "status", "prioridade",
          )
      )
      if busca not in normalizar_texto(campos):
        continue
    resultado.append(linha)
  return resultado
