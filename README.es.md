[English](README.md) · [Türkçe](README.tr.md) · [Deutsch](README.de.md) · [العربية](README.ar.md) · [Kurmancî](README.ku.md) · [Español](README.es.md) · [简体中文](README.zh-CN.md) · [日本語](README.ja.md)

# NextSupport

## Soporte en línea

NextSupport es el módulo de soporte existente de NextLife, con **Java 25 LTS / Spring Boot 4.2** y **Angular 22 / NextDesign**. Utiliza la autenticación compartida de NextID y el agente `support-ai` de NextAI. No tiene base de datos de incidencias, entorno de ejecución Python ni proceso de notificaciones.

Abre `/nextsupport?help=new`. Los enlaces del pie de página compartido pasan `module=<id>` para seleccionar automáticamente el módulo actual. El catálogo incluye los 49 módulos actuales y se filtra por institución y permisos del usuario. Las respuestas usan guías aprobadas y versionadas y citan sus fuentes. La falta de evidencia se indica expresamente; si la generación no está disponible, las guías se pueden leer.

Se exige como mínimo CONFIDENTIAL en las solicitudes a `support-ai`, evitando que la ruta local de Qwen recurra silenciosamente a un proveedor externo. Las conversaciones no crean incidencias ni se guardan para informes o entrenamiento.

## Compilar y ejecutar

```sh
# Java 25
mvn -B -f java-support/pom.xml verify
docker build -t hcc/nextsupport:local .
```

Configura `NEXTSUPPORT_ISSUER_URI`, `NEXTSUPPORT_JWKS_URI`, `NEXTSUPPORT_INSTITUTION_ID`, `NEXTSUPPORT_AUDIENCE` (por defecto, `nextsupport-api`) y `NEXTSUPPORT_NEXTAI_URL`. La API escucha en el puerto 8197. La configuración institucional y las credenciales privadas corresponden a NextConfig.

- `GET /api/nextsupport/health`: Estado del servicio Java, independiente de la inferencia.
- `GET /api/nextsupport/dashboard`: Recuento autorizado de módulos y guías; sin métricas de incidencias.
- `GET /api/nextsupport/online/modules`: Módulos autorizados.
- `GET /api/nextsupport/online/{module}/guides`: Extractos de guías aprobadas.
- `POST /api/nextsupport/online/{module}/answer`: Soporte fundamentado en evidencias.

## Sistema de incidencias retirado

La persona propietaria autorizó retirar el sistema anterior de incidencias y sus registros. Se han eliminado la API y el proceso de trabajo de Python y las dependencias de despliegue de PostgreSQL. Tras la autorización, los antiguos puntos de acceso para incidencias, categorías, servicios y colas devuelven **410 Gone** y derivan al soporte en línea. No se migran incidencias ni el servicio Java las almacena. Las copias de seguridad sin conexión existentes se mantienen fuera del despliegue activo.

[Configuración de Harran](https://github.com/human-centered-computing/nextconfig/tree/main/harran.edu.tr/NextSupport) · [Funcionamiento exclusivamente en Java](docs/JAVA-ONLY.md) · [Historial de la transición](docs/JAVA-ONLINE-SUPPORT-PILOT.md)
