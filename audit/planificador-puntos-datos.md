# Datos del Planificador por puntos (fase 1)

Generado por `tools/gen/planificador_puntos.py` en cada reconstrucción. No se edita a mano:
si algo está mal, se corrige en la ficha del país (tiempo, perro o punto de frontera).

- Puntos de interés: 1318; tiempo leído directamente en 1307, con criterio en 11.
- Puestos fronterizos terrestres: 191; emparejados con seguridad 182, a revisar 19. Puertos y aeropuertos: 56 (no unen dos países por carretera).
- Perro: si 95, condiciones 565, no 528, sin_dato 130.

## Tiempos leídos con criterio

| País | Punto | Texto de la ficha | Días | Criterio |
| --- | --- | --- | --- | --- |
| benin | Parque Nacional de la Pendjari — DESACONSEJADO POR SEGURIDAD | — | 0.5 | sin tiempo en la ficha: medio día por defecto |
| benin | Cascadas de Tanougou y la cordillera de la Atacora — DESACONSEJADO POR SEGURIDAD | — | 0.5 | sin tiempo en la ficha: medio día por defecto |
| benin | Parque Nacional W (UNESCO, transfronterizo) — DESACONSEJADO POR SEGURIDAD | — | 0.5 | sin tiempo en la ficha: medio día por defecto |
| camerun | Mamfe (paso obligado desde Nigeria) | sin pernocta | 0.5 | sin pernocta: medio día |
| camerun | Kumba y el lago cratérico de Barombi Mbo | paso, sin parada | 0.25 | parada breve |
| camerun | Mefou · santuario de primates (Ape Action Africa) | cerrado hasta nuevo aviso; revalidar | 0 | la ficha dice que no se visita o está cerrado |
| mozambique | Reserva Especial de Niassa · excluida por seguridad | no se visita | 0 | la ficha dice que no se visita o está cerrado |
| mozambique | Pemba y Quirimbas · excluidos por seguridad | no se visita | 0 | la ficha dice que no se visita o está cerrado |
| sahara-occidental | Lemsid · la etapa intermedia | parada técnica | 0.25 | parada breve |
| sahara-occidental | Cabo Blanco y La Güera · la foca monje (NO accesible desde aquí) | no visitable en este tramo | 0 | la ficha dice que no se visita o está cerrado |
| zimbabue | Zambezi National Park | incluido arriba | 0 | la ficha dice que no se visita o está cerrado |

## Puestos fronterizos a revisar

`fiable` = a menos de 25 km de los dos países; `oficial` = la ficha no dice que no es un puesto.

| País | Punto | Une con | km al otro país | km al propio | Estado | Oficial |
| --- | --- | --- | --- | --- | --- | --- |
| argelia | Tamanrasset (base del Hoggar y puerta del sur) | — | None | 0.0 | abierta | sí |
| chad | Paso fronterizo de Adré (Sudán) — CERRADO | sudan | 2.0 | 0.0 | cerrada | sí |
| chad | Macizo del Enedi (Patrimonio Mundial UNESCO, 2016) | — | None | 0.0 | abierta | sí |
| egipto | Paso fronterizo de Taba (Egipto-Israel) | — | None | 1.1 | abierta | sí |
| egipto | Paso fronterizo de El Salloum (Egipto-Libia) | libia | 2.3 | 0.0 | cerrada | sí |
| eritrea | Teseney (paso hacia Kassala, Sudán) | sudan | 20.8 | 0.0 | revisar | sí |
| guinea | Frontera · Senegal — Sambaïlo / Koundara (Kalifourou) | senegal | 7.2 | 0.0 | abierta | no |
| guinea | Frontera · Costa de Marfil — N'Zo / Gbapleu (sentido Guinea → Danané) | costa-de-marfil | 2.0 | 0.0 | revisar | sí |
| libia | Paso fronterizo de Sallum–Amsaad (Egipto–Libia) | egipto | 2.5 | 0.0 | cerrada | sí |
| mauritania | Aïn Bentili — puesto militar y tienda | sahara-occidental | 13.2 | 0.0 | abierta | no |
| mauritania | Aduana de Zuérat — trámite del vehículo tras entrar desde Argelia | argelia | 637.7 | 0.0 | abierta | sí |
| niger | Paso de Gaya - Malanville (Benín) | benin | 3.0 | 0.0 | cerrada | sí |
| sahara-occidental | Límite con Marruecos · Tarfaya → Tah: sin frontera internacional | marruecos | 0.0 | 30.3 | abierta | sí |
| sahara-occidental | Enlace norte con Marruecos · Smara → Tan-Tan o El Aaiún → Tarfaya | marruecos | 102.7 | 0.0 | abierta | sí |
| senegal | Paso fronterizo Kalifourou — frontera con Guinea | guinea | 28.3 | 0.0 | abierta | sí |
| senegal | Sambaïlo (Koundara) — primeros controles guineanos tras Kalifourou | guinea | 0.0 | 7.2 | abierta | no |
| seychelles | Port Victoria (puerto de entrada marítimo e Inter Island Quay) | — | None | None | abierta | sí |
| sudan | Paso de Argeen / Arqin (Egipto) | egipto | 0.0 | 0.3 | cerrada | sí |
| sudan-del-sur | Parque Nacional de Badingilo (Patrimonio Mundial de la UNESCO) | — | None | 0.0 | abierta | sí |
