[English](README.md) · [Türkçe](README.tr.md) · [Deutsch](README.de.md) · [العربية](README.ar.md) · [Kurmancî](README.ku.md) · [Español](README.es.md) · [简体中文](README.zh-CN.md) · [日本語](README.ja.md)

# NextSupport

## Piştgiriya serhêl

NextSupport modula heyî ya piştgiriya NextLife ye; bi **Java 25 LTS / Spring Boot 4.2** û **Angular 22 / NextDesign** hatiye pêkanîn. Piştrastkirina hevpar a NextID û ajana `support-ai` ya NextAI bi kar tîne. Databasa tîketan, hawîrdora xebitandinê ya Python an xebatkarê agahdarkirinê nîne.

`/nextsupport?help=new` veke. Girêdanên hevpar ên jêrîn `module=<id>` dişînin da ku modula heyî bixwe were hilbijartin. Katalog hemû 49 modulên heyî vedihewîne û li gorî sazî û mafên modulê tên parzûnkirin. Bersiv rêberên pejirandî yên guhertoyî bi kar tînin û çavkaniyan diyar dikin. Nebûna delîlan eşkere tê gotin. Ger hilberandin tune be, rêber hêj tên xwendin.

Ji `support-ai` re daxwaz herî kêm di pola CONFIDENTIAL de ne, da ku rêya herêmî ya Qwen bê gotin ber bi dabînkerê derve neguhere. Axaftin tîketan çênakin û ji bo rapor an perwerdehiyê nayên tomarkirin.

## Avakirin û xebitandin

```sh
# Java 25
mvn -B -f java-support/pom.xml verify
docker build -t hcc/nextsupport:local .
```

`NEXTSUPPORT_ISSUER_URI`, `NEXTSUPPORT_JWKS_URI`, `NEXTSUPPORT_INSTITUTION_ID`, `NEXTSUPPORT_AUDIENCE` (standard `nextsupport-api`) û `NEXTSUPPORT_NEXTAI_URL` saz bike. API li porta 8197 guhdarî dike. Sazkariyên sazî û agahiyên pejirandinê yên taybet di NextConfig de ne.

- `GET /api/nextsupport/health`: Rewşa xizmeta Java, ji inferansê serbixwe.
- `GET /api/nextsupport/dashboard`: Hejmara modul û rêberên destûrdar; pîvanên tîketan nînin.
- `GET /api/nextsupport/online/modules`: Modulên destûrdar.
- `GET /api/nextsupport/online/{module}/guides`: Beşên rêberên pejirandî.
- `POST /api/nextsupport/online/{module}/answer`: Piştgiriya bi delîl.

## Pergala tîketan a rakirî

Xwedî erê kir ku pergala berê ya tîketan û tomarên wê ji kar bên rakirin. Koda API û xebatkarê Python û girêdayîbûnên PostgreSQL hatin rakirin. Piştî kontrola destûrê xalên dawî yên berê ji bo tîket, kategorî, xizmet û rêzan **410 Gone** vedigerînin û bikarhêneran ber bi piştgiriya serhêl ve dibin. Koça tîketan an cihê tomarkirina wan di xizmeta Java de nîne. Kopiyên ewlehiyê yên offline li derveyî pergala çalak dimînin.

[Saziyên Harran](https://github.com/human-centered-computing/nextconfig/tree/main/harran.edu.tr/NextSupport) · [Xebitandina tenê bi Java](docs/JAVA-ONLY.md) · [Dîroka derbasbûnê](docs/JAVA-ONLINE-SUPPORT-PILOT.md)
