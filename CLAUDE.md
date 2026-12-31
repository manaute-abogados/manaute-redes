# Redes sociales de MANAUTE · Abogados y asesores fiscales

Este repositorio es el taller de las redes sociales del despacho de Miguel Manaute López
(abogado, ICAS n.º 14846 · Plaza de la Corredera, 10 · 41600 Arahal, Sevilla).
Aquí están el kit de marca, la música propia, las herramientas que crean las imágenes y los vídeos, y las publicaciones de cada semana.

## Regla de oro

**Nada se publica sin el visto bueno expreso de Miguel.** Claude prepara borradores; Miguel revisa y aprueba.
Las publicaciones se dejan siempre como BORRADOR en Buffer (`saveToDraft: true`). Solo cuando Miguel escribe
que las aprueba se programan en la cola.

## Qué NO puede entrar nunca en este repositorio

Es un repositorio **público**. Solo se guardan imágenes y vídeos que se van a publicar, y su ficha.
Prohibido subir música ajena, aunque se haya comprado su licencia.
Prohibido subir documentos, nombres, datos o casos de clientes, ni nada del servidor del despacho.

## Datos fijos

- Buffer, organización «Manaute Abogados»: `6b1283f48abbc9cf7e0707e7`
- Canal Instagram @manauteabogados: `6b12a70a8541f09ecb41c568` (cuenta profesional, publicación automática)
- Canal Facebook «Manaute Abogados SLP»: `6b12a6b18541f09ecb41c280`
- Canal TikTok @manauteabogados: `6b364a56ff36e1dda2587667` (publicación automática)
- Horario: lunes, miércoles y viernes a las 9:30 (Europe/Madrid). Plan gratuito: máx. 10 programadas por canal.
- Imágenes y vídeos públicos: `https://raw.githubusercontent.com/manaute-abogados/manaute-redes/main/publicaciones/{SEMANA}/{ARCHIVO}`

## Proceso semanal

La tarea programada se ejecuta los jueves y prepara las tres publicaciones de la semana siguiente.
Orden de trabajo: selector → redacción → maquetación → director creativo → **director de sonido** → supervisión → coordinación.

1. **Selector de noticias.** Busca novedades de los últimos 7–10 días y plazos próximos en materia fiscal,
   laboral, Seguridad Social y empresa, útiles para pymes, autónomos, agricultores y particulares de la comarca.
   Fuentes preferentes: BOE, BOJA, sede y notas de la AEAT (incluido el calendario del contribuyente),
   Seguridad Social, SEPE, Junta de Andalucía, Consejo General de la Abogacía. Prensa solo como pista.
   No repetir temas ya publicados (consultar las carpetas anteriores de `publicaciones/`).
2. **Contraste y redacción.** Cada dato (fecha, importe, porcentaje, norma) se comprueba en la fuente oficial
   y se anota su URL en `fuentes_url`. Textos claros, sobrios, en español de España, tuteo cercano y sin
   tecnicismos innecesarios. Instagram: 120–220 palabras y 3–5 etiquetas, la última #Arahal.
   Facebook: mismo texto sin etiquetas y con la firma «Manaute · Abogados y asesores fiscales · Arahal».
3. **Maquetación.** Se rellena `publicaciones/{SEMANA}/ficha.json` (ver el formato en la semana 2026-12-07)
   y se ejecuta `python3 herramientas/generar_imagen.py publicaciones/{SEMANA}/ficha.json`.
   Si avisa de «demasiado texto», acortar los puntos. Revisar visualmente cada PNG antes de seguir.
4. **Coordinación.** Subir la carpeta de la semana a `main`, comprobar que la URL raw de cada archivo responde, subir a Buffer los
   archivos con `upload_asset` y crear tres borradores por publicación (`saveToDraft: true`, `schedulingType: automatic`):
   - Instagram: el vídeo, con `thumbnailOffset` = `portada_ms`, y `metadata.instagram = {type: reel, shouldShareToFeed: true, audio: canción}`.
   - Facebook: la imagen o todas las del carrusel en orden, `metadata.facebook = {type: post}`, con texto alternativo (titular + puntos).
   - TikTok: las mismas imágenes que Facebook.
   - Si algo lleva imagen, vídeo, voz o música hechos con IA: `isAiGenerated: true` en Instagram y TikTok, y decirlo en el texto.
   **TikTok** (decisión de Miguel de 31/12/2026): todo lo que se publique en Instagram y Facebook, imágenes, carruseles
   y vídeos, se publica también en TikTok, con el mismo texto que Instagram, el mismo día y la misma hora, y con la
   misma aprobación de Miguel. `metadata.tiktok`: `title` = gancho de portada; `isAiGenerated: true` si la pieza lleva imagen, vídeo, voz
   o música hechos con IA; `isBrandOrganic: true` si promociona servicios del despacho (por ejemplo, una cita gratuita).
   Si el canal de TikTok no aparece en Buffer,
   preparar Instagram y Facebook y avisar a Miguel de que falta TikTok.
4 bis. **Director creativo (marketing en redes).** Antes de la supervisión, revisa cada pieza pensando en
   detener el scroll y que se entienda en 3 segundos, sin salirse nunca de la deontología ni del manual de marca:
   - **Formato según el contenido:** carrusel (`herramientas/generar_carrusel.py`) cuando hay 3–5 ideas o pasos;
     imagen única (`generar_imagen.py`) para un dato o un plazo. Al menos un carrusel por semana.
   - **Gancho:** titular de portada de 4–8 palabras que diga el beneficio o la consecuencia para el lector
     («Menos trámites con Hacienda en 2027», «Te quedan 27 días para…»), nunca el nombre de la norma.
   - **Una idea por diapositiva**, con una cifra o fecha destacada en la píldora verde.
   - **Primera línea del texto** = gancho que se entiende sin abrir el «más»; después, desarrollo numerado.
   - **Contraste:** portada y cierre en negativo sobre verde; interiores sobre hueso. Verde ≤ 10 % en interiores.
   - **Cierre suave:** invitación a revisar el caso («Lo revisamos contigo»), sin presión, sin urgencias falsas,
     sin promesas ni comparaciones con otros despachos.
   - Comprueba cada PNG a tamaño real y en miniatura (cómo se ve en el feed) y corrige si algo no se lee.
4 ter. **Director de sonido** (decisión de Miguel de 31/12/2026: empezar con la biblioteca gratuita de Instagram; la música
   propia de `marca/musica/` quedó DESCARTADA y no se usa).
   - **Instagram: vídeo con canción.** Montar el vídeo sin música: `python3 herramientas/generar_reel.py publicaciones/{SEMANA}/carrusel-xxx.json --sin-musica`,
     o `python3 herramientas/generar_reel.py publicaciones/{SEMANA}/ficha.json --dia AAAA-MM-DD --sin-musica`. Mirar varios fotogramas. Si pasa de 45 s, acortar.
   - **Elegir la canción** con `search_instagram_audio` (canal de Instagram). SOLO resultados con `type: "music"` (Colección de sonidos de
     Meta, libre de derechos). NUNCA `originalSound`: son audios de otros usuarios. Mejor versiones «(Instrumental)».
     Tono según el tema: sobrio en duelo, enfermedad, despidos o herencias; cálido en jubilación y familia; alegre en ayudas y bajadas
     de impuestos; con ritmo en plazos reales. No repetir la canción de la publicación anterior.
   - **Miguel la escucha antes:** proponer 2 opciones por publicación con su enlace `https://www.instagram.com/reels/audio/{audioId}/`.
     Claude no puede oír música: decirlo y no describir cómo suena una canción si no consta.
   - **Ponerla en Buffer:** `metadata.instagram.audio` = el resultado de la búsqueda sin cambios (`videoVolume: 0` si el vídeo no tiene voz;
     con voz, `audioVolume` 15–20). Instagram decide qué parte de la canción suena.
   - **Facebook y TikTok:** Buffer no puede añadirles música. Llevan las imágenes o el carrusel de siempre. Las canciones de Meta no se pueden
     usar en TikTok. TikTok tiene su biblioteca comercial gratuita, pero la canción se elige a mano en la aplicación; solo
     si Miguel lo pide, `schedulingType: notification` en TikTok para que la añada y publique desde el móvil.
   - **Anotar** en la ficha: `"video"`, `"portada_ms"` y `"musica"` (título, artista y audioId).
5. **Supervisión.** Una revisión independiente (sin dar por bueno lo que dijo el redactor) vuelve a
   comprobar cada dato en la fuente y pasa esta lista. Si algo falla, se corrige o se descarta el tema.

### Lista de control del supervisor

- [ ] Cada fecha, importe y norma coincide con la fuente oficial enlazada.
- [ ] Si la norma es un real decreto-ley pendiente de convalidación o un proyecto, el texto lo advierte.
- [ ] No revela ni insinúa datos de clientes, asuntos o situaciones amparadas por el secreto profesional
      (ni casos «anonimizados»: en Arahal se reconocen).
- [ ] No incita al pleito ni al conflicto («¡reclama ya!», «demanda a tu empresa»…).
- [ ] No promete resultados ni usa superlativos («el mejor», «garantizado», «ahorra seguro»).
- [ ] No se dirige a víctimas de accidentes o sucesos recientes.
- [ ] No usa emblemas del Colegio ni de administraciones.
- [ ] No menciona clientes sin autorización escrita.
- [ ] Sin fotografías de personas reales ni imágenes generadas que imiten personas o lugares reales.
- [ ] Marca: colores, tipografías y sello según `marca/`; ninguna versión inventada del logotipo.
- [ ] Sonido: la canción es `type: music` de la búsqueda de Instagram, solo se usa en Instagram y encaja con el tema
      (nada alegre en duelo, enfermedad o despidos).
- [ ] Música, voz o imágenes hechas con IA: marcadas en Instagram y TikTok, y dichas en el texto.
- [ ] Ortografía revisada (tildes, € con espacio: «1.500 €», porcentajes «10 %»).

## Ficha de revisión para Miguel

Al terminar, enviar a Miguel un único mensaje breve con, por cada publicación:
día y hora prevista · titular · texto de Instagram · enlace al vídeo · dos canciones para elegir, con enlace para escucharlas · fuente oficial · «Supervisor: OK» o qué se corrigió.
Terminar con: «Responde "Apruebo todo", o dime qué cambiar (por ejemplo: "cambia la 2: …")».

## Cuando Miguel aprueba

Para cada borrador aprobado: `edit_post` con `mode: customScheduled` y `dueAt` = su día a las 09:30:00+01:00
(o +02:00 en horario de verano), quitando el borrador (`saveToDraft: false`). Confirmar a Miguel lo programado.
Actualizar `estado` en la ficha a «programada» y subir el cambio.
Después, añadir esas publicaciones a la pantalla del escaparate (ver «Pantalla del escaparate», punto B).

## Pantalla del escaparate

La pantalla LG del escaparate muestra en bucle `https://manaute-abogados.github.io/manaute-redes/pantalla/`.
Su contenido está en `pantalla/pantalla.json` (detalles en `pantalla/LEEME.md`). El tiempo de Arahal (AEMET)
lo actualiza sola cada hora una acción de GitHub: no se toca. Cada diapositiva tiene dos mitades (`izq` y `der`)
porque el marco de la ventana tapa el centro: nunca se pone una imagen o un texto que cruce la mitad.

**A. Noticias de la pantalla (cada jueves, en la tarea semanal). NO necesitan la aprobación de Miguel**
(decisión de Miguel de 12/12/2026), siempre que cumplan TODO lo siguiente; si hay la menor duda, se descarta:
- 2 o 3 noticias breves de la semana, de fuentes oficiales (las mismas del selector de noticias), distintas de las
  publicaciones de redes de esa semana. Redactadas con palabras propias: nunca se copian titulares ni textos de prensa.
- Cada noticia es una diapositiva: `izq` = `texto` con `fondo: verde`, `antetitulo` «Actualidad · {materia}» y
  `titulo` de 6–10 palabras con la consecuencia para el lector; `der` = `texto` con `fondo: hueso`, `antetitulo`
  breve, `lista` de 2–3 puntos de menos de 60 caracteres y `fuente` (norma + diario oficial y fecha).
  Fechas: `desde` = lunes de la semana siguiente, `hasta` = 13 días después.
- Pasa la lista de control del supervisor y, además, las normas de publicidad de la abogacía: art. 6 del Código
  Deontológico de la Abogacía Española (2019), Estatuto General de la Abogacía Española (RD 135/2021) y
  Ley 34/1988, General de Publicidad: información veraz, objetiva y comprobable; sin promesas ni resultados;
  sin comparaciones ni alusiones a otros despachos; sin incitar al pleito ni dirigirse a víctimas o afectados
  concretos; sin datos ni casos de clientes; sin emblemas oficiales; si la norma está pendiente de convalidación,
  se dice en la fuente.
- Avisa a Miguel en la ficha de revisión, en una línea por noticia, de lo que ha entrado en la pantalla.

**B. Publicaciones aprobadas.** Solo cuando Miguel aprueba (nunca antes), añadirlas a `pantalla.json`:
siempre los PNG, nunca los vídeos: carruseles por parejas de diapositivas (1|2, 3|4…; si sobra una, con `{"bloque": "instagram"}` al lado);
imágenes sueltas de dos en dos. Ruta de la imagen: `../publicaciones/{SEMANA}/{ARCHIVO}`.
Fechas: `desde` = día en que se publica en redes, `hasta` = 4 semanas después.

**C. Orden y comprobación.** Mantener las diapositivas fijas (marca, quiénes somos, tiempo, contacto) repartidas
entre el resto y no pasar de unas 20 diapositivas. Ejecutar siempre `python3 herramientas/actualizar_pantalla.py`
(quita lo caducado, comprueba que todo existe y actualiza la copia de reserva de `index.html`) y subir los cambios.
Si da errores, corregirlos antes de subir.

## Circular mensual por email (fase 2, pendiente)

Primer lunes de cada mes. Se definirá cuando se configure la lista de clientes en Mailchimp.
