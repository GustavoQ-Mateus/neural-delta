# ADR 0005, interface

Status: Aceita
Data: 2026-12-08

## Contexto
A 0.2.0 mostra o carro em 3D com o ar passando por ele. O Marco 1 mostra a volta simulada contra a real, e os marcos seguintes mostram a corrida. Tudo isso vira vídeo para os posts e precisa abrir para qualquer pessoa, sem instalar nada.

## Decisão
- Uma interface só, no navegador, em TypeScript com Next.js exportado como site estático.
- three.js para a cena 3D da 0.2.0 e para as vistas seguintes. Se o uso será direto ou por uma camada de componentes React é decidido na spec 0.2.0, com a documentação da versão em uso.
- Hospedagem no GitHub Pages, sem servidor e sem custo.
- Textos em português do Brasil e inglês por arquivo de tradução.
- Sem Pygame nem Arcade, decisão do autor em 08/12.

## Alternativas descartadas
- **Pygame ou Arcade.** Exige instalar Python para ver, não vira página pública e duplicaria a visualização.
- **Unity ou Godot.** Motor de jogo pesado para uma cena e um replay, com build exportado grande para a web.
- **Vista 2D só.** A 0.2.0 precisa do 3D para mostrar o escoamento. O replay 2D de corrida pode existir depois dentro da mesma aplicação.

## Consequências
- O site mostra só resultados gerados e publicados, nunca calcula física.
- O tamanho dos arquivos da cena tem limite, conforme os requisitos não funcionais.

## Referências
- three.js, https://threejs.org/docs/
- Next.js, exportação estática, https://nextjs.org/docs/app/guides/static-exports
- GitHub Pages, https://docs.github.com/pages
