# Pantalla del escaparate

Página que muestra en bucle la pantalla LG 55XS4J-B del escaparate del despacho (1920 x 1080, horizontal).

- Dirección para la pantalla («Play via URL»): https://manaute-abogados.github.io/manaute-redes/pantalla/
- Vista previa con el marco de la ventana dibujado: añadir `#marco` al final de la dirección.
- Comprobar la franja del marco desde la calle: añadir `#ajuste` (se pinta en rojo).

El contenido está en `pantalla.json`. La página lo vuelve a leer en cada vuelta (como mucho cada hora)
y se recarga sola de madrugada, solo si en ese momento hay conexión (si no, seguiría en blanco). Solo tiene en marcha la diapositiva visible: nunca dos vídeos a la vez. Si no hay conexión, sigue con la última copia que lleva dentro `index.html`.

## Reglas

- Publicaciones de redes: solo las **ya aprobadas por Miguel**. Noticias de la pantalla: sin aprobación, con las normas de `CLAUDE.md` (apartado «Pantalla del escaparate»).
- Cada diapositiva tiene dos mitades (`izq` y `der`) porque el marco de la ventana tapa unos 8 cm en el centro.
  La franja libre se ajusta en `marco` (`centro` y `ancho`, en píxeles; 160 px ≈ 10 cm).
- La pantalla no tiene altavoces: vídeos siempre con subtítulos.
- El tiempo (`tiempo.json`, fuente AEMET) lo actualiza cada hora la acción `.github/workflows/tiempo.yml`
  con `herramientas/tiempo_aemet.py`. Necesita el secreto `AEMET_API_KEY`. La clave de AEMET **caduca a los 3 meses**:
  si los datos tienen más de 6 horas, la pantalla oculta el tiempo sola. Para renovarla, pedir una clave nueva en
  https://opendata.aemet.es/centrodedescargas/altaUsuario y sustituir el secreto. Nunca poner la clave en un archivo.
