# Registro del protocolo de auditoría de traducciones (pre-registro)

Fecha de registro: 2026-12-04. Este documento se registra antes de iniciar la anotación doble y antes de calcular cualquier acuerdo.

## Alcance
- Ítems auditados por el anotador principal (Juan Camilo Bejarano Triana): 250 de MGSM (data/mgsm250.json) y 175 de Belebele con sus pasajes (data/belebele175.json). La línea base limpia se calcula sobre estos mismos ítems; las corridas previas con 300 ítems de Belebele se consideran exploratorias.
- Criterio de anotación: ¿la versión en español tiene el mismo sentido que el original en inglés y llevaría al lector a la misma respuesta? Etiqueta: misma respuesta / no misma respuesta (error). Para cada error se propone una corrección.
- La anotación del anotador principal es completamente humana. Cualquier revisión asistida por IA se reporta aparte, como comparación, y no entra en el acuerdo.

## Calibración
- 20 ítems, fuera del cálculo de acuerdo.
- Criterio para aprobarla, fijado antes de revisar las respuestas: coincidir con el anotador principal en al menos 16 de 20 ítems (80 %).
- Si ningún candidato la aprueba, se ajusta la guía y se repite la calibración antes de continuar.
- Al momento de este registro, el anotador principal no había revisado las respuestas de calibración de los candidatos.

## Lote ciego para el segundo anotador
- Parte A, muestra aleatoria simple: 30 ítems de MGSM y 30 de Belebele, elegidos con scripts/muestra_aleatoria.py, semilla 20261204, sin usar las marcas del anotador principal. Ids en data/muestra_aleatoria_ids.json.
- Parte B: todos los ítems que el anotador principal marque como error.
- A y B se mezclan al azar en un solo archivo (semilla 20261205). El segundo anotador no sabe cuáles fueron marcados, ni conoce los resultados del modelo ni qué ítems tuvieron mayor sobrecosto.
- Ronda 1: juicio ciego (misma respuesta / error) de todo el lote. Ronda 2, después de calcular el acuerdo: el segundo anotador valida las correcciones propuestas para los ítems marcados como error. Las dos rondas separadas evitan que ver una corrección revele qué ítems fueron marcados.

## Medidas de acuerdo (sobre la Parte A, por dataset)
- Kappa de Cohen con intervalo de confianza del 95 % (bootstrap, 2000 remuestreos, semilla 20261206), porcentaje de acuerdo y matriz de confusión.
- Como medida suplementaria, registrada desde ahora por la baja prevalencia esperada de errores: AC1 de Gwet con su intervalo de confianza del 95 %.
- Acuerdo reportado por separado en los ítems que el anotador principal marcó como error y en los que marcó como correctos.
- Acuerdo sobre la Parte B reportado aparte.
- El acuerdo se calcula antes de resolver desacuerdos. Se conservan las anotaciones independientes originales.

## Errores no detectados y expansión
- Tasa estimada de errores no detectados = ítems de la Parte A que, tras resolver el desacuerdo, resultan error y el anotador principal había marcado como correctos, dividido por el total de la Parte A, por dataset.
- Umbral: 5 %. Si se supera en algún dataset, se amplía la doble anotación con 150 ítems aleatorios adicionales de ese dataset.

## Resolución de desacuerdos
- Con una tercera persona: por mayoría.
- Sin ella: por consenso, contrastando con la guía, documentando la decisión de cada ítem.

## Reporte
En el artículo se describe como auditoría completa por un anotador principal, con validación independiente parcial por un segundo anotador. Si el acuerdo sale bajo, se reporta y se discute dónde se concentró el desacuerdo.
