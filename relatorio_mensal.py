"""Relatório mensal dos chamados (lógica pura, sem preços/valores).

Definições usadas na tela, para não misturar mês com situação atual:
- abertos no mês: data_abertura dentro do mês escolhido;
- concluídos no mês: data_finalizacao dentro do mês (status CONCLUÍDA);
- em andamento / aguardando: chamados abertos no mês ainda não concluídos;
- vencidos: abertos no mês, prazo passado e ainda não concluídos;
- por prioridade: chamados abertos no mês;
- por técnico (operador): concluídos no mês e em andamento atribuídos.
"""
from datetime import date, datetime

import os_regras

MESES = (
    "Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho",
    "Julho", "Agosto", "Setembro", "Outubro", "Novembro", "Dezembro",
)

_FORMATOS = (
    "%d/%m/%Y %H:%M",
    "%d/%m/%Y",
    "%Y-%m-%d %H:%M",
    "%Y-%m-%d",
)


def analisar_data(valor):
  """Aceita os formatos gravados pelo app; inválido vira None."""
  texto = str(valor or "").strip()
  if not texto:
    return None
  for formato in _FORMATOS:
    try:
      return datetime.strptime(texto, formato).date()
    except ValueError:
      continue
  return None


def _campo(item, nome):
  try:
    return item[nome]
  except (KeyError, IndexError, TypeError):
    return None


def _no_mes(data, ano, mes):
  return data is not None and data.year == ano and data.month == mes


def mes_valido(ano, mes, hoje=None):
  """Normaliza ano/mês pedidos; fora da faixa, volta para o mês atual."""
  hoje = hoje or date.today()
  try:
    ano = int(ano)
    mes = int(mes)
  except (TypeError, ValueError):
    return hoje.year, hoje.month
  if not 2000 <= ano <= 2100 or not 1 <= mes <= 12:
    return hoje.year, hoje.month
  return ano, mes


def mes_vizinho(ano, mes, delta):
  total = (ano * 12 + (mes - 1)) + delta
  return total // 12, total % 12 + 1


def resumo_mensal(ordens, ano, mes, hoje=None):
  hoje = hoje or date.today()
  abertos = []
  concluidos = []
  for ordem in ordens or []:
    if _no_mes(analisar_data(_campo(ordem, "data_abertura")), ano, mes):
      abertos.append(ordem)
    status = str(_campo(ordem, "status") or "").strip().upper()
    if status == "CONCLUÍDA" and _no_mes(
        analisar_data(_campo(ordem, "data_finalizacao")), ano, mes
    ):
      concluidos.append(ordem)

  em_andamento = [
      o for o in abertos
      if str(_campo(o, "status") or "").strip().upper() == "EM ANDAMENTO"
  ]
  aguardando = [
      o for o in abertos
      if str(_campo(o, "status") or "").strip().upper() == "ABERTA"
  ]
  vencidos = [
      o for o in abertos
      if os_regras.os_vencida(
          _campo(o, "prazo"), _campo(o, "status"), hoje=hoje
      )
  ]

  por_prioridade = {p: 0 for p in os_regras.PRIORIDADES}
  for ordem in abertos:
    prioridade = os_regras.normalizar_prioridade(_campo(ordem, "prioridade"))
    por_prioridade[prioridade] += 1

  tecnicos = {}
  for ordem in concluidos:
    nome = str(_campo(ordem, "operador") or "").strip() or "Sem técnico"
    tecnicos.setdefault(nome, {"tecnico": nome, "concluidos": 0,
                               "em_andamento": 0})
    tecnicos[nome]["concluidos"] += 1
  for ordem in ordens or []:
    status = str(_campo(ordem, "status") or "").strip().upper()
    if status != "EM ANDAMENTO":
      continue
    nome = str(_campo(ordem, "operador") or "").strip() or "Sem técnico"
    tecnicos.setdefault(nome, {"tecnico": nome, "concluidos": 0,
                               "em_andamento": 0})
    tecnicos[nome]["em_andamento"] += 1
  por_tecnico = sorted(
      tecnicos.values(),
      key=lambda t: (-t["concluidos"], -t["em_andamento"], t["tecnico"]),
  )

  anterior_ano, anterior_mes = mes_vizinho(ano, mes, -1)
  proximo_ano, proximo_mes = mes_vizinho(ano, mes, 1)
  return {
      "ano": ano,
      "mes": mes,
      "mes_nome": MESES[mes - 1],
      "abertos": len(abertos),
      "concluidos": len(concluidos),
      "em_andamento": len(em_andamento),
      "aguardando": len(aguardando),
      "pendentes": len(em_andamento) + len(aguardando),
      "vencidos": len(vencidos),
      "por_prioridade": [
          {"prioridade": p, "total": por_prioridade[p]}
          for p in os_regras.PRIORIDADES
      ],
      "por_tecnico": por_tecnico,
      "anterior": {"ano": anterior_ano, "mes": anterior_mes},
      "proximo": {"ano": proximo_ano, "mes": proximo_mes},
  }
