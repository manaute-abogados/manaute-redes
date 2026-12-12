# Pantalla del escaparate

Página que muestra en bucle la pantalla LG 55XS4J-B del escaparate del despacho (1920 x 1080, horizontal).

- Dirección para la pantalla («Play via URL»): https://manaute-abogados.github.io/manaute-redes/pantalla/
- Vista previa con el marco de la ventana dibujado: añadir `#marco` al final de la dirección.
- Comprobar la franja del marco desde la calle: añadir `#ajuste` (se pinta en rojo).

El contenido está en `pantalla.json`. La página lo vuelve a leer en cada vuelta (como mucho cada hora)
y se recarga sola de madrugada. Si no hay conexión, sigue con la última copia que lleva dentro `index.html`.

## Reglas

- Solo entra material **ya aprobado por Miguel** (publicaciones con estado «programada» o «publicada»).
- Cada diapositiva tiene dos mitades (`izq` y `der`) porque el marco de la ventana tapa unos 8 cm en el centro.
  La franja libre se ajusta en `marco` (`centro` y `ancho`, en píxeles; 160 px ≈ 10 cm).
- La pantalla no tiene altavoces: vídeos siempre con subtítulos.
- El tiempo (`tiempo.json`, fuente AEMET) aparece solo cuando exista ese archivo.
