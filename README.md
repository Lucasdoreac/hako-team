# HAKO Team

Página pública de downloads e missões dos mods **Marreta** e **Guardião** para **Minecraft Java 26.4.1 (Fabric)**.

**[Abrir a página → https://lucasdoreac.github.io/hako-team/](https://lucasdoreac.github.io/hako-team/)**

![Prévia da página HAKO Team mostrando os mods Marreta e Guardião](docs/previa-social.png)

## Downloads (gerado de `catalogo.json`; não edite à mão)

<!--catalogo:downloads-->
- **Marreta** 0.1.0 (Alpha, Minecraft Java 26.4.1 · Fabric): [`hako-marreta-fabric-0.1.0.jar`](https://lucasdoreac.github.io/hako-team/hako-marreta-fabric-0.1.0.jar), SHA-256 `a3c49758a67d370501fe45ca5bbfcf3b9dde55e4d7ca3d788e7fb1a249b4a4ce`
- **Guardião** 0.1.0 (Alpha, Minecraft Java 26.4.1 · Fabric): [`guardiao-original-0.1.0.jar`](https://lucasdoreac.github.io/hako-team/guardiao-original-0.1.0.jar), SHA-256 `7968b334af76a053082ce289ef864204112cf17fa3a1371a8e96eab117cf63b0`
- **Marreta** 0.1.2 (Release, Minecraft Java 26.4.1 · Fabric): [`hako-marreta-fabric-0.1.2.jar`](https://lucasdoreac.github.io/hako-team/hako-marreta-fabric-0.1.2.jar), SHA-256 `04c8254b1a365c70e1ba551a208acfa9fe3c081ed78067ffa6d527be3163cea7`
- **Marreta Bedrock** 1.3.10 (Release, Minecraft Bedrock): [arquivo em CurseForge](https://www.curseforge.com/minecraft-bedrock/addons/marreta/files/10587281), publicada e confirmada em 2026-12-24. Sem cópia nem hash locais. Última checagem pública 2026-12-27: inconclusiva (HTTP 403 sem login; não apaga a confirmação anterior).
- **Marreta** 0.1.3 (Release, Minecraft Java 26.4.1 · Fabric): [arquivo em itch.io](https://lucasdoreac.itch.io/marreta-java), publicada e confirmada em 2026-12-27. Sem cópia nem hash locais.
- **Marreta Bedrock** 1.3.11 (Release, Minecraft Bedrock): [arquivo em itch.io](https://lucasdoreac.itch.io/marreta), publicada e confirmada em 2026-12-27. Sem cópia nem hash locais.
- Marreta 0.1.1 (Minecraft Java 26.4.1 · Fabric) · candidata anterior, sem download.
<!--/catalogo:downloads-->
- **Integridade dos arquivos:** [`docs/SHA256SUMS`](docs/SHA256SUMS)

## Como instalar

1. Use **Java 25** e instale o [Fabric Loader](https://fabricmc.net/use/installer/) `0.20.1` ou superior para **Minecraft Java 26.4.1**.
2. Coloque a [Fabric API](https://modrinth.com/mod/fabric-api) `0.169.5+26.4.1` e os arquivos `.jar` escolhidos na pasta `mods` do jogo.
3. Abra o perfil Fabric e teste em um mundo novo.

> Os JARs são exclusivos para Minecraft Java. Instale só uma versão por mod. A itch.io oferece Java 0.1.3 e Bedrock 1.3.11. O JAR 0.1.2 continua no Pages. No CurseForge, a última informação sobre Java 0.1.2 é de análise pendente.

## Missões da comunidade

Envie ideias ou problemas sem precisar criar conta pela seção [Missões](https://lucasdoreac.github.io/hako-team/#missoes). O texto é enviado em privado para a equipe, e o protocolo gerado permite acompanhar o andamento no próprio navegador.

---

Projeto independente da comunidade. Sem vínculo oficial com a Mojang ou a Microsoft.

## Catálogo de versões (fonte única)

Tudo o que a página e este README dizem sobre versões vem de [`catalogo.json`](catalogo.json). Não edite os blocos `<!--catalogo:...-->` à mão.

- Atualizar: edite `catalogo.json`, rode `python3 scripts/catalogo.py gerar`, abra PR. O CI roda `validar` e `tests/test_catalogo.py`; hash diferente, arquivo ausente, Release sem `evidencia_publicacao` e `confirmado_em`, ou link para preview/repositório privado bloqueiam o merge.
- Estados: `publicado` (JAR hospedado em `docs/`, hash conferido), `candidata` e `nao-verificada` (nunca têm link). Só vira Release com prova da publicação oficial.
- Depois de uma publicação aprovada (CurseForge, GitHub): um PR muda a entrada para `publicado` e copia o JAR aprovado para `docs/`. Nada aqui envia ou publica arquivos.
- Checagem diária e após cada push na `main`: `python3 scripts/catalogo.py online` baixa cada JAR pela URL pública e compara o hash. 404, 403, erro ou hash diferente falham, nunca aprovam.
- Reverter: `git revert` do merge do catálogo; o Pages (`main`, `/docs`) volta ao estado anterior.
