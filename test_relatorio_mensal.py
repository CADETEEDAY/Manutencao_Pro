import unittest
from datetime import date

import relatorio_mensal


def os_(abertura, status="ABERTA", finalizacao=None, prioridade="NORMAL",
        prazo="", operador=""):
  return {
      "data_abertura": abertura,
      "status": status,
      "data_finalizacao": finalizacao,
      "prioridade": prioridade,
      "prazo": prazo,
      "operador": operador,
  }


class RelatorioMensalTest(unittest.TestCase):

  def test_resumo_do_mes(self):
    ordens = [
        os_("02/12/2026 09:00", "CONCLUÍDA", "03/12/2026 10:00",
            "URGENTE", operador="Ana"),
        os_("05/12/2026 09:00", "EM ANDAMENTO", prioridade="ALTA",
            prazo="2026-12-10", operador="Ana"),
        os_("06/12/2026 09:00", "ABERTA", prioridade="BAIXA"),
        # Aberta em novembro, concluída em dezembro: conta só concluída.
        os_("28/11/2026 09:00", "CONCLUÍDA", "01/12/2026 08:00",
            operador="Bruno"),
        # Outro mês: fora de tudo.
        os_("02/11/2026 09:00", "CONCLUÍDA", "03/11/2026 08:00",
            operador="Ana"),
        os_("data quebrada", "ABERTA"),
    ]
    r = relatorio_mensal.resumo_mensal(
        ordens, 2026, 12, hoje=date(2026, 12, 22)
    )
    self.assertEqual(r["mes_nome"], "Dezembro")
    self.assertEqual(r["abertos"], 3)
    self.assertEqual(r["concluidos"], 2)
    self.assertEqual(r["em_andamento"], 1)
    self.assertEqual(r["aguardando"], 1)
    self.assertEqual(r["pendentes"], 2)
    self.assertEqual(r["vencidos"], 1)
    prioridades = {p["prioridade"]: p["total"] for p in r["por_prioridade"]}
    self.assertEqual(
        prioridades,
        {"BAIXA": 1, "NORMAL": 0, "ALTA": 1, "URGENTE": 1},
    )
    self.assertEqual(
        r["por_tecnico"],
        [
            {"tecnico": "Ana", "concluidos": 1, "em_andamento": 1},
            {"tecnico": "Bruno", "concluidos": 1, "em_andamento": 0},
        ],
    )

  def test_mes_invalido_volta_para_atual_e_vizinhos(self):
    hoje = date(2026, 12, 22)
    self.assertEqual(
        relatorio_mensal.mes_valido("x", 99, hoje=hoje), (2026, 12)
    )
    self.assertEqual(relatorio_mensal.mes_vizinho(2026, 12, 1), (2027, 1))
    self.assertEqual(relatorio_mensal.mes_vizinho(2026, 1, -1), (2025, 12))

  def test_vazio(self):
    r = relatorio_mensal.resumo_mensal([], 2026, 12, hoje=date(2026, 12, 22))
    self.assertEqual(r["abertos"], 0)
    self.assertEqual(r["por_tecnico"], [])


if __name__ == "__main__":
  unittest.main()
