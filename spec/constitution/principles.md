# Principios innegociables

> Borrador (2026-12-06), pendiente de aprobación de la propietaria. Son los de
> OGR Data adaptados a un núcleo compartido; valen para OGR-CoreBlock, OGR
> SupraBlock y OGR InfraBlock.

Toda spec, plan y tarea los cumple. Si una tarea no puede cumplir alguno, se
para y se pregunta a la propietaria.

1. **La spec manda.** No se implementa nada que no esté en una spec aprobada.
   Lo que falta se marca `[NECESITA ACLARACIÓN: …]` y se pregunta.
2. **Cambio = primero la spec.** Un requisito nuevo o distinto actualiza el
   `spec.md` (y se enseña el diff) antes de tocar el código.
3. **Números con referencia externa.** Toda fórmula se valida contra una
   fuente publicada, una solución cerrada, un caso de verificación o el
   programa de referencia, nunca contra lo que el código imprime hoy.
4. **Lo común, una vez.** Lo que calculan igual un talud y un túnel vive en
   OGR-CoreBlock y los programas lo usan por una etiqueta fijada; nadie lo
   copia ni lo cambia fuera de aquí.
5. **Cálculo separado de la interfaz.** El núcleo no conoce Qt, VTK, idiomas ni
   unidades de usuario; la interfaz pregunta al núcleo y no copia sus reglas.
6. **Por lotes.** El núcleo calcula un bloque o diez mil muestras con la misma
   llamada; el probabilístico no es un bucle de la interfaz.
7. **Tests como puerta.** Cada tarea termina con la suite en verde.
8. **La interfaz respeta al usuario** ([guía de interfaz](guia-de-interfaz.md)):
   resultado a la vista, deshacer antes que preguntar, nada gris sin decir por
   qué, sin patrones engañosos.
9. **Datos abiertos y locales.** Formatos legibles, sin red ni telemetría.
10. **Sin nombres del programa de referencia** (regla 9 de `AGENTS.md`).
11. **Idioma.** Código, identificadores y API en inglés; interfaz en inglés y
    español; specs y notas en español.
