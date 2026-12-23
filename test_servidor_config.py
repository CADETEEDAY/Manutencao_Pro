import os
import tempfile
import unittest

import servidor_config


class ServidorConfigTest(unittest.TestCase):

  def test_vazio_e_local(self):
    self.assertEqual(servidor_config.normalizar_url_servidor(""), "")
    self.assertEqual(servidor_config.normalizar_url_servidor(" local "), "")
    self.assertEqual(
        servidor_config.normalizar_url_servidor("http://127.0.0.1:5000"), ""
    )

  def test_https_normalizado(self):
    self.assertEqual(
        servidor_config.normalizar_url_servidor("empresa.exemplo.com/"),
        "https://empresa.exemplo.com",
    )
    self.assertEqual(
        servidor_config.normalizar_url_servidor(
            "https://empresa.exemplo.com:8443/manutencao/"
        ),
        "https://empresa.exemplo.com:8443/manutencao",
    )

  def test_rejeita_http_e_credencial(self):
    for texto in (
        "http://empresa.exemplo.com",
        "https://usuario:senha@empresa.exemplo.com",
        "https://empresa.exemplo.com/?x=1",
        "https://",
    ):
      with self.assertRaises(ValueError):
        servidor_config.normalizar_url_servidor(texto)

  def test_gravar_ler_e_limpar(self):
    with tempfile.TemporaryDirectory() as pasta:
      caminho = os.path.join(pasta, "servidor.txt")
      self.assertEqual(servidor_config.url_destino(caminho),
                       servidor_config.URL_LOCAL)
      servidor_config.gravar_url_servidor(
          "empresa.exemplo.com", caminho=caminho
      )
      self.assertEqual(
          servidor_config.url_destino(caminho),
          "https://empresa.exemplo.com",
      )
      servidor_config.gravar_url_servidor("", caminho=caminho)
      self.assertEqual(servidor_config.url_destino(caminho),
                       servidor_config.URL_LOCAL)
      # Arquivo corrompido não pode impedir o app de abrir.
      with open(caminho, "w", encoding="utf-8") as f:
        f.write("http://invalido.exemplo.com")
      self.assertEqual(servidor_config.url_destino(caminho),
                       servidor_config.URL_LOCAL)


if __name__ == "__main__":
  unittest.main()
