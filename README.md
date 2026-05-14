# Graficky Mini-Lab

Jednoducha skolni aplikace v Pythonu, ktera ukazuje zakladni temata z pocitacove grafiky:

- prace s pixely v obrazku,
- odstiny sedi,
- zmena jasu,
- redukce barev,
- zvyseni sytosti barev,
- zvyseni kontrastu,
- zvyrazneni barevnych rozdilu pro colorblind/Ishihara testy,
- rozmazani a ostreni pomoci konvoluce,
- detekce hran Sobelovym operatorem,
- histogram jasu,
- 2D transformace testovacich obrazku pomoci matice 3x3.

Rozhrani pouziva moderni Tkinter theme `sv-ttk`, aby aplikace vypadala bliz Windows 11.
Aplikace ma prepinac `Light mode` / `Dark mode`; vychozi je tmavy sedy rezim.


## funkce

- **Odstiny sedi**: z hodnot `R, G, B` se vypocita jeden jas.
- **Jas + / Jas -**: ke kazde barevne slozce se pricte nebo odecte konstanta.
- **Mene barev**: barvy se zaokrouhli jen na nekolik moznych urovni.
- **Vice barev**: zvysi se sytost barev, takze rozdily mezi barvami jsou vyraznejsi.
- **Vetsi kontrast**: svetle pixely jsou svetlejsi a tmave pixely tmavsi.
- **Auto kontrast**: obrazek se automaticky roztahne na co nejvetsi rozsah jasu.
- **Cervena vs zelena**: rozdil mezi cervenou a zelenou slozkou se prevede na jas.
- **Modra vs zluta**: rozdil mezi modrou a zlutou slozkou se prevede na jas.
- **Barevne rozdily**: ukaze, kde se barvy hodne lisi, i kdyz jas vypada podobne.
- **Rozmazani**: pixel se nahradi prumerem okoli.
- **Ostreni**: zvyrazni se rozdily mezi pixelem a jeho okolim.
- **Hrany - Sobel**: hledaji se mista, kde se rychle meni jas.
- **Histogram**: graf ukazuje, kolik pixelu ma konkretni hodnotu jasu od 0 do 255.
- **2D transformace**: meni se poloha, rotace a velikost vybraneho testovaciho obrazku.

## Slozka s testy barvocitu

Obrazky pro druhou zalozku vloz do slozky `obrazky barvocitu` nebo `obrázky barvocitu` ve stejne slozce jako program.
Program podporuje soubory `.png`, `.jpg`, `.jpeg` a `.bmp`.
V zalozce `2D transformace` je vlevo seznam obrazku ze slozky. Tlacitkem `Obnovit seznam` se seznam znovu nacte.

Pri prezentaci muzes rict, ze test barvocitu je bran jako 2D objekt. Program mu meni polohu, rotaci a meritko pomoci matice 3x3. Zaroven lze zapnout rezim zobrazeni, ktery prevede barevne rozdily na lepe viditelny jasovy rozdil.

## Tip pro colorblind testy

U bublinovych testu s cisly zkus nejdriv `Vice barev`, potom `Vetsi kontrast`.
Kdyz cislo porad neni videt, pouzij `Cervena vs zelena` nebo `Barevne rozdily`.
Tyto funkce neleci barvoslepost, jen prepoctou barevne rozdily tak, aby byly videt jako rozdily jasu.
