# SATS: edición canónica, cobertura y premios por ronda

TR8 es un hub: vincular las fuentes antes de combinarlas. No usar coincidencias de nombre solas para fusionar torneos o jugadores, ni dar por vigente un dato antiguo.

## Identidad de torneo 2026
Auditoría del fichero histórico autorizado y calendario WTA disponible. Se enlazan por circuito, temporada, identificador numérico explícito y categoría compatible; referencias internas conservadas. Región, fechas, cuadro y sede se verifican aparte. Un enlace de identidad no implica que todos los datos de la edición sean exactos.

- WTA 55/55 y WTA125 67/67: **122 enlaces de calendario** sin duplicados, sin registros del calendario sin enlazar y sin conflictos. Etiqueta Finals/Championships es una equivalencia documentada, no prueba de sede.
- ATP 62 candidatos; Challenger 265 candidatos; solo identificadores de origen (no calendario oficial verificado). No sustituir el objetivo ATP provisional 63 por el recuento 62. Hay que reconciliar la diferencia y el ámbito de eventos especiales.
- ITF masculino 629/632 y femenino 603/609 con código candidato; nueve sin código. Los campos de reserva numéricos no son identificadores oficiales verificados. No usar las URL ATP para torneos ITF.
- 327 candidatos ATP/CH × cuatro posibles modalidades = 1.308 slots; añadir los 488 slots WTA/WTA125. Todo desconocido hasta evidencia; QD puede no existir. No lanzar peticiones automáticas a servidores con acceso denegado.

Los informes de ejecución y CSV de candidatos son privados; no publicar el histórico ni los PDFs. El CSV ATP/CH se puede dar al lector local como inventario provisional, no como calendario certificado. Mantener `expected` y `basis` sin certificar.

## Premios y puntos exactos
El lector nuevo comprueba que:
1. La lectura previa del PDF tiene recibo 200, hash correcto, estado read y enlace con torneo/edición.
2. El PDF local conserva su hash, modalidad y año. Cada fila de encabezados del pie coincide con todas las parejas importe/puntos; un bloque ambiguo o conflictivo se marca para revisión.
3. Guardar fase, etapa, moneda explícita, importe, puntos publicados, página, referencia del PDF y evidencia textual. No sumar todos los escalones. El importe mostrado para dobles no se divide entre jugadores sin validar alcance de premio por equipo; no equivale a ingreso real.
4. Vincular con regla de ranking por edición y modalidad, contrastar diferencias antes de adjudicar puntos a un jugador. Guardar importes como evidencia de premios por ronda en BBDD. No confundir subtotales globales, puntos ATP/WTA y premios.

Prueba privada: seis documentos WTA (dos eventos × MDS, QS y MDD) devuelven 27 filas de ronda, con moneda EUR explícita, sin conflictos de pie. QD no cubierto. Test suite adicional: 12 pruebas sintéticas; no hay PDF real en Git. No hay despliegue gráfico ni alerta en vivo. Datos listos para una revisión privada e integración del normalizador.

## Siguiente
Resolver identidad de los nombres abreviados del PDF con plantilla de cuadro/semillas y evidencia inequívoca; no identificar a un jugador por inicial y apellido solos. No inferir lesión a partir de WO o ascenso a cuadro principal. Mantener todos los calendarios, limitar fichas activas a jugadores con estadísticas; adjuntar nuevas observaciones a perfil al actualizar en segundo plano.
