# es-audit — revisión humana de traducciones

Página estática para que anotadores bilingües revisen si la traducción al español de un ítem de benchmark (MGSM, Belebele) dice lo mismo que el original en inglés. Parte del proyecto [es-reasoning-finetune](https://github.com/jkzero87/es-reasoning-finetune) (semillero IASOFT, UNIMINUTO).

- Una pantalla por ítem, botones en lenguaje simple; los códigos (O/E/A/T/U) se guardan por detrás.
- El avance se guarda en el navegador del anotador (localStorage); no hay servidor ni cuentas.
- Mide el tiempo por ítem; al final el anotador envía sus respuestas por WhatsApp, correo, copia o archivo.
- Conjuntos en `data/<set>.json`, elegidos con `?set=<nombre>` (por defecto `calibracion`). Los JSON nunca llevan la clave de respuestas.

Códigos: O = dice lo mismo · E = cambia un dato o lo que se pregunta · A = ambigua · T = término mal traducido · U = no estoy seguro.

Herramientas: `tools/csv_to_set.py` (CSV → conjunto) y `tools/parse_results.py` (respuesta recibida → CSV).

Datos: MGSM (CC BY-SA 4.0) y Belebele (CC BY-SA 4.0), textos originales sin corregir.
