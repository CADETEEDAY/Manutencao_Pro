import historico_os as h


def test_comentario():
  assert h.validar_comentario("  Cheguei no local  ") == (
      "Cheguei no local", ""
  )
  assert h.validar_comentario("   ")[1]
  assert h.validar_comentario("x" * (h.MAX_COMENTARIO + 1))[1]


def test_linha_do_tempo_ordenada():
  os_item = {
      "solicitante": "Portaria",
      "problema": "Vazamento",
      "data_abertura": "20/12/2026 08:00",
      "status": "CONCLUÍDA",
      "operador": "Robson",
      "data_finalizacao": "22/12/2026 10:00",
      "servico_executado": "Trocado o reparo",
  }
  eventos = [
      {"tipo": "CONCLUSAO", "autor": "Robson", "texto": "Trocado o reparo",
       "data_hora": "22/12/2026 10:00"},
      {"tipo": "COMENTARIO", "autor": "Maria", "texto": "Falta a peça",
       "data_hora": "21/12/2026 09:30"},
      {"tipo": "ASSUMIDA", "autor": "Robson", "texto": "",
       "data_hora": "20/12/2026 09:00"},
      {"tipo": "ABERTURA", "autor": "Cadete", "texto": "Vazamento",
       "data_hora": "20/12/2026 08:00"},
  ]
  linha = h.montar_linha_do_tempo(os_item, eventos)
  assert [i["tipo"] for i in linha] == [
      "ABERTURA", "ASSUMIDA", "COMENTARIO", "CONCLUSAO",
  ]
  assert linha[2]["autor"] == "Maria"
  assert linha[2]["rotulo"] == "Comentário"


def test_os_antiga_sem_eventos():
  os_item = {
      "solicitante": "Gerência",
      "problema": "Portão travado",
      "data_abertura": "01/12/2026 07:00",
      "status": "CONCLUÍDA",
      "operador": "Robson",
      "data_finalizacao": "02/12/2026 11:00",
      "servico_executado": "Motor ajustado",
  }
  linha = h.montar_linha_do_tempo(os_item, [])
  assert [i["tipo"] for i in linha] == ["ABERTURA", "CONCLUSAO"]
  assert linha[0]["autor"] == "Gerência"
  assert linha[1]["texto"] == "Motor ajustado"


def test_os_aberta_antiga_so_abertura():
  linha = h.montar_linha_do_tempo(
      {"solicitante": "Apto 302", "problema": "Infiltração",
       "data_abertura": "23/12/2026 08:00", "status": "ABERTA"},
      None,
  )
  assert len(linha) == 1
  assert linha[0]["tipo"] == "ABERTURA"


import unittest


class HistoricoOsTest(unittest.TestCase):
  def test_tudo(self):
    test_comentario()
    test_linha_do_tempo_ordenada()
    test_os_antiga_sem_eventos()
    test_os_aberta_antiga_so_abertura()
