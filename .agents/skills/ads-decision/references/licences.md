# Dependencies and credits · Dipendenze e crediti

The optional Italian interactive workbook uses the Python standard library to build a standalone HTML file. The browser runs native HTML, CSS and JavaScript with no extra runtime library, storage service or network requests. Local and hosted editions use the same AiDefine assets and unmodified Montserrat WOFF2 described below. The standalone page embeds the complete SIL OFL notice under the method and licence section.

These notes cover AiDefine Ads Intelligence and the preserved educational lab.

AiDefine created these fictional campaigns for the lab. Michele Miconi’s book is a companion reference. The package contains no book manuscript, platform assets or advertiser reports. The notices on this page cover third-party components only.

## Reading and printing

The exercises are plain Markdown and PDF. Readers may use any compatible viewer. Subsets of Liberation Sans, Serif and Mono are embedded in the PDFs. The fonts are replaceable at layout time. No standalone font files are included.

Liberation fonts, version 2.1.5. Digitized data copyright (c) 2010 Google Corporation. Copyright (c) 2012 Red Hat, Inc. Licensed under the [SIL Open Font License 1.1](https://openfontlicense.org/open-font-license-official-text/). The license permits commercial use and embedding in documents. If redistributing font software separately, retain its copyright notices and license and observe the conditions on modifications, reserved names and standalone sale.

## Legacy Field Lab commands

[Python](https://docs.python.org/3/license.html) 3.11 or later and its standard library are the only runtime requirements for the command line and tests. They use no third-party packages. Python is provided by the reader and can be replaced by a compatible interpreter. The PSF license permits commercial use. Anyone bundling Python should retain the applicable license and copyright notices, including notices for incorporated components, and document modifications as required. This package distributes no interpreter.

## Optional AI practice

You can read the prompts and the Codex skill as text. Using a hosted assistant is optional and subject to the chosen provider’s terms. No model, client, SDK or service credentials are bundled. Handwritten answers and the answer key cover the same cases.

## In italiano

Il quaderno richiede solo un lettore PDF. I caratteri Liberation sono incorporati nei documenti. Per il programma originale del laboratorio e i suoi dieci test basta Python 3.9 o successivo, con la libreria standard. Non occorre un servizio di IA per svolgere gli esercizi. Le licenze sopra indicate riguardano esclusivamente i componenti di terzi.
## Ads Intelligence runtime

The new package requires Python 3.11+ and its standard library. SQLite is public domain in upstream distribution and included in standard CPython builds. History is optional and replaceable with a host store. The standard library core has no third-party install requirement. On systems without an IANA zone database, install the optional tzdata wheel. The Python wrapper uses Apache-2.0 and the IANA data are generally public domain. Preserve the upstream notices if bundling.

| Component | Purpose and substitute | License and distribution |
|---|---|---|
| openpyxl, et_xmlfile | Optional XLSX import/export, replace with CSV | MIT, retain copyright and license text when distributing |
| defusedxml | Required for XLSX input, omit XLSX support to remove | PSF license, retain conditions and notices |
| ReportLab | Optional PDF writer, print HTML instead | BSD-style, retain copyright, conditions and disclaimer |
| Pillow | ReportLab dependency, replace with PDF engine | MIT-CMU, retain notices |
| charset-normalizer | ReportLab dependency, replace with PDF engine | MIT, retain notices |
| Bitstream Vera | Subset embedded in generated report PDFs by ReportLab, replace with another licensed font | [Full notice](bitstream-vera-license.txt). Preserve copyright and permission. No separate font sale. Observe naming restrictions for modifications. No standalone font file bundled. |

These licenses permit commercial use subject to their conditions. Python packages and system fonts are not redistributed. The application does not include SDKs or a Postgres driver. A host supplying a compatible database connection must review its own driver, infrastructure and platform terms. Setuptools, ruff, mypy, coverage and PyYAML are optional packaging or validation tools. No hosted model dependency.

Two public data subsets in the development distribution carry CC BY 4.0. See the development project's data/samples/NOTICE.md for credits and adaptations. Other research materials are links only. AiDefine software and operational skill instructions carry the MIT license in LICENSE. The workbook, brand and book are separate. See NOTICE.md at the package root.

## Static distribution page

The page is plain HTML, CSS and JavaScript with no runtime CDN. The AiDefine Universe imagery, white AiDefine logo and Italian book cover come from the supplied AiDefine brand and publication files. Their use is excluded from the software license. [Montserrat Latin variable](https://fonts.gstatic.com/s/montserrat/v31/JTUSjIg1_i6t8kCHKm459WlhyyTh89Y.woff2) comes from Google Fonts, copyright 2024 The Montserrat.Git Project Authors. The unmodified WOFF2 is redistributed under SIL OFL 1.1 with the full notice in website/assets/OFL.txt. Commercial embedding is permitted subject to the license, including its conditions on standalone sale, notices, modifications and naming. It can be replaced by a system sans serif. The builder requires only standard-library Python. GitHub Actions uses a pinned actions/checkout only for optional CI. No action code or browser automation dependency is in the runtime.

Il nuovo motore richiede Python 3.11 o successivo. Excel e PDF sono facoltativi. Il pacchetto della skill contiene solo esempi sintetici. Il progetto di sviluppo include anche i due estratti pubblici con i rispettivi crediti.

Version 0.2.0 uses Python standard-library decimal, datetime, zoneinfo, hashlib and JSON. It adds no runtime dependency. Time zone data may come from the operating system or the optional tzdata package listed here.
