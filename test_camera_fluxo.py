"""Regressão: 'Tirar Foto' abria a galeria.

O HTML já marcava capture nos inputs de câmera, mas o
CustomWebChromeClient ignorava o FileChooserParams e chamava sempre
createIntent() (seletor de fotos). Estes testes prendem o contrato
entre os dois lados; a abertura real da câmera só dá para confirmar
no aparelho.
"""
import pathlib
import re
import unittest

RAIZ = pathlib.Path(__file__).parent
APP = (RAIZ / "app.py").read_text(encoding="utf-8")
JAVA = (RAIZ / "src" / "CustomWebChromeClient.java").read_text(encoding="utf-8")


class TestFluxoCamera(unittest.TestCase):
    def test_java_respeita_capture_e_abre_camera(self):
        self.assertIn("fileChooserParams.isCaptureEnabled()", JAVA)
        self.assertIn("MediaStore.ACTION_IMAGE_CAPTURE", JAVA)
        self.assertIn("MediaStore.EXTRA_OUTPUT", JAVA)

    def test_java_sem_capture_mantem_seletor(self):
        self.assertIn("fileChooserParams.createIntent()", JAVA)

    def test_camera_publica_antes_de_conferir_e_le_bytes(self):
        # Regressão build-194: câmera abria, mas a foto não aparecia.
        # A checagem antiga olhava a coluna SIZE com IS_PENDING=1
        # (pode vir 0/nula com a foto gravada), apagava a foto e
        # devolvia null. Agora publica antes e lê os bytes.
        self.assertIn("publicarFoto(cameraUri);", JAVA)
        self.assertLess(
            JAVA.index("publicarFoto(cameraUri);"),
            JAVA.index("fotoGravada(cameraUri)"),
        )
        self.assertIn("openInputStream(uri)", JAVA)
        # Câmera que ignora EXTRA_OUTPUT devolve a Uri no data.
        self.assertIn("resultadosDoIntent(data)", JAVA)

    def test_inputs_tirar_foto_tem_capture_e_galeria_nao(self):
        inputs = re.findall(r'<input type="file" accept="image/\*"([^>]*)>', APP)
        self.assertTrue(inputs)
        com_capture = [i for i in inputs if "capture=" in i]
        sem_capture = [i for i in inputs if "capture=" not in i]
        # defeito, concluído e foto 3x4 (novo/editar) tiram foto;
        # galerias e logo escolhem arquivo
        self.assertGreaterEqual(len(com_capture), 4)
        self.assertGreaterEqual(len(sem_capture), 3)


if __name__ == "__main__":
    unittest.main()
