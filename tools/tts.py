#!/usr/bin/env python
"""Voz con edge-tts que confía en el certificado del proxy de la sesión en la nube.

Uso: /root/videotools/bin/python tools/tts.py "texto" salida.mp3 [voz]
Voces útiles: es-CR-JuanNeural, es-CR-MariaNeural, es-MX-JorgeNeural, es-MX-DaliaNeural
"""
import asyncio
import os
import ssl
import sys

import edge_tts.communicate as communicate

CA = "/root/.ccr/ca-bundle.crt"
if os.path.exists(CA):
    communicate.SSL_CTX = ssl.create_default_context(cafile=CA)

text, out = sys.argv[1], sys.argv[2]
voice = sys.argv[3] if len(sys.argv) > 3 else "es-CR-JuanNeural"
asyncio.run(communicate.Communicate(text, voice).save(out))
print(out)
