# Więcej niż okienko czatu

Interaktywna prezentacja z seminarium na Wydziale Mechatroniki Politechniki Warszawskiej (październik 2026): jak wyciągnąć z modelu językowego więcej niż z okienka czatu. Sześć części: Obsidian jako pamięć, terminal, slajdy w HTML, MCP, bonus o dekompilacji i wnioski.

**Otwórz w przeglądarce:** https://kamil-janusz-kalinowski.github.io/wiecej-niz-okienko-czatu/

**English version:** https://kamil-janusz-kalinowski.github.io/wiecej-niz-okienko-czatu/en/

Sterowanie: strzałki zmieniają slajdy, `N` pokazuje notatki prelegenta, `T` zmienia motyw, `F` włącza pełny ekran. Demo na slajdach (graf notatek, symulacja hologramu na GPU, historia w gicie) działa na żywo w przeglądarce.

Prezentacja to jeden plik `index.html` (klip wideo leży obok, w `media/`), bez zależności poza czcionkami Google Fonts. Przycisk PL/EN na dolnym pasku przełącza język i zostaje na tym samym slajdzie.

## Wersja angielska

`en/index.html` jest generowany z polskiego pliku, nie edytuj go ręcznie. Po zmianie w `index.html`:

```
python tools/i18n.py build
```

Skrypt podmienia teksty według słownika w `tools/en/*.json` i wypisuje to, czego w słowniku brakuje. Nowe polskie zdania dopisz do słownika i zbuduj ponownie.

Klip na slajdzie „Tak to wygląda w praktyce” pochodzi z teasera projektu Universal Modder (rehan-remade, licencja MIT). Minecraft i GTA V są znakami towarowymi swoich właścicieli.

Autor: Kamil Kalinowski, Instytut Mikromechaniki i Fotoniki PW.
