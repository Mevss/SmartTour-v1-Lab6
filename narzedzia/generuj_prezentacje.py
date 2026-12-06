# Generator pierwszej wersji prezentacji SmartTour na Lab 6 (Czesc 1, wariant A, bez LLM).
# Uzycie (z glownego folderu projektu):  python Lab6/narzedzia/generuj_prezentacje.py
# Wynik: Lab6/SmartTour_prezentacja_lab6_v1.pptx
# Kolory warstw sa identyczne z panelem HTML (panel.html):
#   Dane = niebieski, Decyzje = zielony, Sterowanie = pomaranczowy, Otoczenie/Broker = szary.

from pathlib import Path
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "Lab6" / "SmartTour_prezentacja_lab6_v1.pptx"

# Paleta (spojna z panelem HTML i estetyka poprzednich prezentacji)
NAVY = RGBColor(0x0F, 0x17, 0x2A)       # ciemne tlo tytulowe i naglowki
NAVY_LIGHT = RGBColor(0x1E, 0x29, 0x3B) # ciemna karta na slajdzie 1
BG = RGBColor(0xF8, 0xFA, 0xFC)         # jasne tlo slajdow
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
TEXT = RGBColor(0x0F, 0x17, 0x2A)
MUTED = RGBColor(0x47, 0x55, 0x69)
BORDER = RGBColor(0xCB, 0xD5, 0xE1)

DANE = RGBColor(0x25, 0x63, 0xEB)
DANE_BG = RGBColor(0xDB, 0xEA, 0xFE)
DEC = RGBColor(0x16, 0xA3, 0x4A)
DEC_BG = RGBColor(0xDC, 0xFC, 0xE7)
STER = RGBColor(0xEA, 0x58, 0x0C)
STER_BG = RGBColor(0xFF, 0xED, 0xD5)
GRAY_BG = RGBColor(0xE2, 0xE8, 0xF0)
GRAY_DARK = RGBColor(0x33, 0x41, 0x55)
WARN_BG = RGBColor(0xFE, 0xF9, 0xC3)
WARN_TXT = RGBColor(0x71, 0x3F, 0x12)
WARN_BD = RGBColor(0xEA, 0xB3, 0x08)

FONT = "Segoe UI"
MONO = "Consolas"


def new_prs():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    return prs


def set_bg(slide, color):
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text


def add_text(slide, x, y, w, h, text, size=14, bold=False, color=TEXT,
             align=PP_ALIGN.LEFT, font=FONT, valign=MSO_ANCHOR.TOP):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = valign
    tf.margin_left = tf.margin_right = Inches(0.04)
    tf.margin_top = tf.margin_bottom = Inches(0.02)
    for i, line in enumerate(text.split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        r = p.add_run()
        r.text = line
        r.font.name = font
        r.font.size = Pt(size)
        r.font.bold = bold
        r.font.color.rgb = color
    return tb


def add_box(slide, x, y, w, h, fill_color=WHITE, border_color=BORDER,
            text="", size=13, bold=False, color=TEXT, align=PP_ALIGN.CENTER,
            valign=MSO_ANCHOR.MIDDLE, shape=MSO_SHAPE.ROUNDED_RECTANGLE,
            border_pt=1.2, font=FONT):
    sh = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    sh.fill.solid()
    sh.fill.fore_color.rgb = fill_color
    if border_color is None:
        sh.line.fill.background()
    else:
        sh.line.color.rgb = border_color
        sh.line.width = Pt(border_pt)
    if text:
        tf = sh.text_frame
        tf.word_wrap = True
        tf.vertical_anchor = valign
        tf.margin_left = tf.margin_right = Inches(0.1)
        tf.margin_top = tf.margin_bottom = Inches(0.06)
        for i, line in enumerate(text.split("\n")):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.alignment = align
            r = p.add_run()
            r.text = line
            r.font.name = font
            r.font.size = Pt(size)
            r.font.bold = bold
            r.font.color.rgb = color
    return sh


def add_arrow(slide, x, y, w, h, direction="right", color=GRAY_DARK):
    kind = {
        "right": MSO_SHAPE.RIGHT_ARROW,
        "left": MSO_SHAPE.LEFT_ARROW,
        "down": MSO_SHAPE.DOWN_ARROW,
        "up": MSO_SHAPE.UP_ARROW,
        "lr": MSO_SHAPE.LEFT_RIGHT_ARROW,
        "ud": MSO_SHAPE.UP_DOWN_ARROW,
    }[direction]
    sh = slide.shapes.add_shape(kind, Inches(x), Inches(y), Inches(w), Inches(h))
    sh.fill.solid()
    sh.fill.fore_color.rgb = color
    sh.line.fill.background()
    return sh


def add_header(slide, title, subtitle, num, person):
    set_bg(slide, BG)
    # Gorny pasek
    add_box(slide, 0, 0, 13.333, 0.92, fill_color=WHITE, border_color=None,
            shape=MSO_SHAPE.RECTANGLE)
    add_box(slide, 0, 0.92, 13.333, 0.03, fill_color=BORDER, border_color=None,
            shape=MSO_SHAPE.RECTANGLE)
    add_text(slide, 0.55, 0.12, 9.8, 0.42, title, size=24, bold=True, color=NAVY)
    add_text(slide, 0.55, 0.54, 10.2, 0.3, subtitle, size=12.5, color=MUTED)
    add_box(slide, 11.15, 0.24, 1.65, 0.42, fill_color=GRAY_BG, border_color=None,
            text=f"Slajd {num}/9 · Os. {person}", size=10.5, bold=True, color=GRAY_DARK)


def add_table(slide, x, y, w, h, headers, rows, col_widths=None, font_size=11.5,
              header_bg=NAVY):
    tbl_shape = slide.shapes.add_table(
        len(rows) + 1, len(headers), Inches(x), Inches(y), Inches(w), Inches(h)
    )
    tbl = tbl_shape.table
    if col_widths:
        for i, cw in enumerate(col_widths):
            tbl.columns[i].width = Inches(cw)
    for c, htxt in enumerate(headers):
        cell = tbl.cell(0, c)
        cell.fill.solid()
        cell.fill.fore_color.rgb = header_bg
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = cell.text_frame.paragraphs[0]
        r = p.add_run()
        r.text = htxt
        r.font.name = FONT
        r.font.size = Pt(font_size)
        r.font.bold = True
        r.font.color.rgb = WHITE
    for r_idx, row in enumerate(rows):
        bg = WHITE if r_idx % 2 == 0 else RGBColor(0xF1, 0xF5, 0xF9)
        for c_idx, val in enumerate(row):
            cell = tbl.cell(r_idx + 1, c_idx)
            cell.fill.solid()
            cell.fill.fore_color.rgb = bg
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = cell.text_frame.paragraphs[0]
            r = p.add_run()
            r.text = val
            r.font.name = FONT
            r.font.size = Pt(font_size)
            r.font.bold = (c_idx == 0)
            r.font.color.rgb = TEXT
    return tbl


def build():
    prs = new_prs()
    blank = prs.slide_layouts[6]

    # =========================================================================
    # SLAJD 1: Tytul, cel i status Czesci 1
    # =========================================================================
    s = prs.slides.add_slide(blank)
    set_bg(s, NAVY)
    add_box(s, 0.7, 0.55, 3.6, 0.38, fill_color=STER, border_color=None,
            text="SYSTEMY INTELIGENTNE · LAB 6", size=11, bold=True, color=WHITE)
    add_text(s, 0.7, 1.15, 11.8, 0.85, "SmartTour", size=46, bold=True, color=WHITE)
    add_text(s, 0.7, 2.02, 11.8, 0.55,
             "Część 1 zakończona: wieloagentowy system planu dnia (Wariant A, bez LLM)",
             size=21, color=RGBColor(0xCB, 0xD5, 0xE1))
    add_text(s, 0.7, 2.68, 11.5, 0.65,
             "System układa plan zwiedzania Gdańska pod profil, pogodę i tłok, a po zmianie warunków\n"
             "sam przeplanowuje resztę dnia i rozprasza ruch poza przeciążone miejsca.",
             size=15, color=RGBColor(0x94, 0xA3, 0xB8))

    # Ramka z przykladowym powiadomieniem
    add_box(s, 0.7, 3.62, 11.9, 1.05, fill_color=NAVY_LIGHT, border_color=WARN_BD,
            border_pt=1.8, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    add_text(s, 0.95, 3.72, 4.0, 0.28, "PRZYKŁADOWE POWIADOMIENIE PROAKTYWNE",
             size=10.5, bold=True, color=RGBColor(0xFA, 0xCC, 0x15))
    add_text(s, 0.95, 4.05, 11.4, 0.48,
             "„O 12:00 zacznie padać. Zamiast: Park Oliwski. Proponuję: Bazylika Mariacka (15:30).”",
             size=18, bold=True, color=WHITE)

    # 3 kafelki metryk
    kafelki = [
        ("8 agentów", "w 3 warstwach (Dane, Decyzje, Sterowanie)", DANE),
        ("8 działań proaktywnych", "+ stałe rozpraszanie ruchu we wzorze (1 - tłok)", DEC),
        ("16 / 16 scenariuszy", "zweryfikowane automatycznie, 100% powtarzalności", STER),
    ]
    for i, (big, desc, acc) in enumerate(kafelki):
        x = 0.7 + i * 4.05
        add_box(s, x, 5.0, 3.8, 1.35, fill_color=NAVY_LIGHT, border_color=acc, border_pt=1.6)
        add_text(s, x + 0.2, 5.14, 3.4, 0.45, big, size=22, bold=True, color=WHITE)
        add_text(s, x + 0.2, 5.65, 3.4, 0.55, desc, size=12, color=RGBColor(0xCB, 0xD5, 0xE1))

    add_text(s, 0.7, 6.75, 11.9, 0.4,
             "Zespół: [Imię Nazwisko 1, Imię Nazwisko 2, Imię Nazwisko 3]   ·   Gdańsk   ·   Node-RED + MQTT (Mosquitto)",
             size=12, color=RGBColor(0x94, 0xA3, 0xB8))
    add_notes(s,
              "Osoba 1 (0:40)\n"
              "Część 1 projektu jest skończona i sprawdzona. Nie będziemy powtarzać całego konceptu z Lab 3 - "
              "skupimy się na architekturze, uzasadnieniu decyzji, ograniczeniach i mostku do części LLM, "
              "a na końcu pokażemy 3-minutowe demo na żywo.")

    # =========================================================================
    # SLAJD 2: Droga do wersji koncowej (Lab 1 -> Lab 6)
    # =========================================================================
    s = prs.slides.add_slide(blank)
    add_header(s, "Droga do wersji końcowej (Lab 1 -> Lab 6)",
               "Upraszczaliśmy projekt według jednej zasady: zostaje to, co wnosi nową cechę architektury", 2, 1)

    etapy = [
        ("Lab 1\nKoncept", "8 agentów\n12 działań\nplan porównania", GRAY_BG, GRAY_DARK, TEXT),
        ("Lab 2\nPełna próba", "zegar, 15 atrakcji\ndashboard\nza dużo kodu", GRAY_BG, GRAY_DARK, TEXT),
        ("Lab 3\nWersja lite", "8 agentów, 8 działań\nzero paczek\nwyniki w Debug", DANE_BG, DANE, TEXT),
        ("Lab 6 (TERAZ)\nWariant A v1", "panel HTML (UI)\nmetryki planu\ntest 16/16", STER_BG, STER, TEXT),
        ("Część 2\nWariant B (LLM)", "te same tematy MQTT\n4 agentów LLM\n(LangGraph)", DEC_BG, DEC, TEXT),
    ]
    for i, (head, body, bgc, bdc, tc) in enumerate(etapy):
        x = 0.55 + i * 2.52
        add_box(s, x, 1.35, 2.18, 2.35, fill_color=bgc, border_color=bdc, border_pt=1.8)
        add_text(s, x + 0.1, 1.48, 1.98, 0.65, head, size=14.5, bold=True, color=bdc, align=PP_ALIGN.CENTER)
        add_text(s, x + 0.1, 2.22, 1.98, 1.35, body, size=12, color=tc, align=PP_ALIGN.CENTER)
        if i < len(etapy) - 1:
            add_arrow(s, x + 2.23, 2.36, 0.24, 0.3, "right", bdc)

    add_text(s, 0.55, 4.05, 12.2, 0.35, "CO ŚWIADOMIE WYCIĘLIŚMY I DLACZEGO?",
             size=12, bold=True, color=MUTED)
    wyciete = [
        ("Zegar symulacji  ->  zdarzenia z godziną",
         "Zegar psuł powtarzalność testów i zmuszał do czekania podczas pokazu. Zdarzenia z wpisaną godziną dają 100% determinizmu pod porównanie A vs B.",
         STER),
        ("12  ->  8 działań proaktywnych",
         "Pozostałe 4 (zachód słońca, podsumowanie, weekend, dostępność) nie wnosiły nic nowego architektonicznie - to ten sam mechanizm alert -> Monitor lub zwykły filtr.",
         DANE),
        ("Ciężki dashboard  ->  cienki panel HTML",
         "Zamiast doinstalowywać paczki Node-RED w Dockerze, serwowana jest jedna strona HTML podpięta pod MQTT. Zero logiki w UI - zadziała też w Wariancie B.",
         DEC),
    ]
    for i, (t, d, acc) in enumerate(wyciete):
        x = 0.55 + i * 4.15
        add_box(s, x, 4.48, 3.95, 2.45, fill_color=WHITE, border_color=BORDER)
        add_box(s, x, 4.48, 3.95, 0.1, fill_color=acc, border_color=None, shape=MSO_SHAPE.RECTANGLE)
        add_text(s, x + 0.18, 4.72, 3.6, 0.52, t, size=14, bold=True, color=NAVY)
        add_text(s, x + 0.18, 5.3, 3.6, 1.5, d, size=12, color=MUTED)

    add_notes(s,
              "Osoba 1 (1:00)\n"
              "Pierwsza wersja z Lab 2 działała, ale miała zegar symulacji i ciężki dashboard - była trudna do "
              "wytłumaczenia i niepowtarzalna. Wycięliśmy wszystko, co nie pokazuje nowej cechy systemu "
              "wieloagentowego, a w Lab 6 dodaliśmy cienki panel demo i metryki planu.")

    # =========================================================================
    # SLAJD 3: Architektura 3-warstwowa i 8 agentow (glowny schemat blokowy)
    # =========================================================================
    s = prs.slides.add_slide(blank)
    add_header(s, "Architektura systemu: 3 warstwy, 8 agentów, 1 broker",
               "Luźne powiązanie (Loose Coupling): agenci nie znają swoich adresów - rozmawiają wyłącznie przez Mosquitto", 3, 1)

    # Lewa kolumna: Otoczenie
    add_box(s, 0.55, 1.3, 2.55, 4.15, fill_color=GRAY_BG, border_color=GRAY_DARK, border_pt=1.5)
    add_text(s, 0.65, 1.4, 2.35, 0.32, "OTOCZENIE (nie agenci)", size=10.5, bold=True, color=GRAY_DARK, align=PP_ALIGN.CENTER)
    add_box(s, 0.75, 1.88, 2.15, 1.35, fill_color=WHITE, border_color=GRAY_DARK,
            text="Użytkownik /\nPanel demo (HTML)\n\nprośba, plan, notify", size=12, bold=True)
    add_box(s, 0.75, 3.55, 2.15, 1.6, fill_color=WHITE, border_color=GRAY_DARK,
            text="Symulator źródeł\n(udaje zewnętrzne API)\n\npogoda, tłok,\nzamknięcia, wydarzenia", size=11.5, bold=True)

    # Strzalki Otoczenie <-> Broker
    add_arrow(s, 3.18, 2.4, 0.45, 0.3, "lr", GRAY_DARK)
    add_arrow(s, 3.18, 4.2, 0.45, 0.3, "right", GRAY_DARK)

    # Srodek: Broker MQTT
    add_box(s, 3.72, 1.3, 1.85, 4.15, fill_color=NAVY, border_color=NAVY,
            text="BROKER\nMQTT\n\nMosquitto\n\ntematy:\nsmarttour/...\n\nwspólna\nkoperta JSON",
            size=13, bold=True, color=WHITE)

    # Strzalki Broker <-> 3 warstwy
    add_arrow(s, 5.65, 1.85, 0.48, 0.28, "lr", STER)
    add_arrow(s, 5.65, 3.22, 0.48, 0.28, "lr", DEC)
    add_arrow(s, 5.65, 4.65, 0.48, 0.28, "lr", DANE)

    # Prawa strona: 3 warstwy
    # 1. Sterowanie
    add_box(s, 6.22, 1.3, 6.55, 1.25, fill_color=STER_BG, border_color=STER, border_pt=1.6)
    add_text(s, 6.38, 1.37, 3.2, 0.28, "WARSTWA STEROWANIA (2)", size=10.5, bold=True, color=STER)
    add_box(s, 6.42, 1.72, 2.95, 0.7, fill_color=WHITE, border_color=STER,
            text="Koordynator  (stały pipeline)", size=12, bold=True)
    add_box(s, 9.6, 1.72, 2.95, 0.7, fill_color=WHITE, border_color=STER,
            text="Monitor  (proaktywny filtr)", size=12, bold=True)

    # 2. Decyzje
    add_box(s, 6.22, 2.75, 6.55, 1.25, fill_color=DEC_BG, border_color=DEC, border_pt=1.6)
    add_text(s, 6.38, 2.82, 3.2, 0.28, "WARSTWA DECYZJI (2)", size=10.5, bold=True, color=DEC)
    add_box(s, 6.42, 3.17, 2.95, 0.7, fill_color=WHITE, border_color=DEC,
            text="Rekomendacje  (ranking godzinowy)", size=12, bold=True)
    add_box(s, 9.6, 3.17, 2.95, 0.7, fill_color=WHITE, border_color=DEC,
            text="Planowanie  (harmonogram)", size=12, bold=True)

    # 3. Dane
    add_box(s, 6.22, 4.2, 6.55, 1.25, fill_color=DANE_BG, border_color=DANE, border_pt=1.6)
    add_text(s, 6.38, 4.27, 3.2, 0.28, "WARSTWA DANYCH (4)", size=10.5, bold=True, color=DANE)
    dane_ag = ["Profil", "Pogoda", "Atrakcje", "Tłum i\nTransport"]
    for i, nm in enumerate(dane_ag):
        add_box(s, 6.4 + i * 1.56, 4.62, 1.46, 0.7, fill_color=WHITE, border_color=DANE,
                text=nm, size=11.5, bold=True)

    # 3 zasady pod schematem
    zasady = [
        ("1 zakładka = 1 agent", "Jedna odpowiedzialność i własny stan (mqtt in -> function -> mqtt out)."),
        ("Zero połączeń wprost", "Każda wiadomość idzie przez Mosquitto - pełna separacja komponentów."),
        ("Gotowość na podmianę", "W Części 2 wyłączamy 4 zakładki i podpinamy agentów LLM na tych samych tematach."),
    ]
    for i, (t, d) in enumerate(zasady):
        x = 0.55 + i * 4.15
        add_box(s, x, 5.75, 3.95, 1.25, fill_color=WHITE, border_color=BORDER)
        add_text(s, x + 0.16, 5.86, 3.65, 0.32, t, size=13.5, bold=True, color=NAVY)
        add_text(s, x + 0.16, 6.22, 3.65, 0.68, d, size=11.5, color=MUTED)

    add_notes(s,
              "Osoba 1 (1:20)\n"
              "Podział na 3 warstwy nie jest przypadkowy: agenci danych wiedzą coś o świecie, agenci decyzji coś "
              "z tego liczą, a sterowanie pilnuje kolejności i reaguje na zmiany. W Części 2 podmieniamy głównie "
              "decyzje i sterowanie na LLM, a warstwa danych zostaje bez zmian.")

    # =========================================================================
    # SLAJD 4: Kontrakt komunikacji MQTT
    # =========================================================================
    s = prs.slides.add_slide(blank)
    add_header(s, "Kontrakt komunikacji: tematy, koperta i 2 wzorce",
               "Jedna szyna MQTT obsługuje zarówno synchroniczny pipeline, jak i asynchroniczne alerty", 4, 2)

    # Lewa polowa: tabela wzorcow i tematow
    add_text(s, 0.55, 1.18, 7.6, 0.3, "TOPOLOGIA TEMATÓW I WZORCE KOMUNIKACJI", size=11.5, bold=True, color=MUTED)
    add_table(
        s, 0.55, 1.52, 7.65, 3.6,
        headers=["Wzorzec", "Temat MQTT", "Kto -> kto i po co"],
        rows=[
            ["Request / Response", "smarttour/agent/{nazwa}/req\nsmarttour/agent/{nazwa}/res",
             "Koordynator <-> agent.\nWiązanie po correlation_id."],
            ["Publish / Subscribe\n(Event-Driven)", "smarttour/{źródło}/alert\nsmarttour/monitor/replan",
             "Agenci danych -> Monitor -> Koordynator.\nReakcja bez udziału użytkownika."],
            ["Interfejs użytkownika", "smarttour/user/u1/request\n.../plan  oraz  .../notify",
             "Użytkownik/Panel <-> Koordynator.\nPlan czyta też Monitor."],
            ["Surowe źródła\n(bez koperty)", "smarttour/src/weather, crowd,\nclosures, events",
             "Symulator -> agenci danych.\nFormat jak prawdziwe API."],
        ],
        col_widths=[1.85, 2.75, 3.05], font_size=11
    )

    add_box(s, 0.55, 5.38, 7.65, 1.55, fill_color=DANE_BG, border_color=DANE, border_pt=1.4)
    add_text(s, 0.75, 5.5, 7.25, 0.3, "DLACZEGO TAKI PODZIAŁ?", size=11.5, bold=True, color=DANE)
    add_text(s, 0.75, 5.82, 7.25, 1.0,
             "• correlation_id chroni przed pomieszaniem odpowiedzi ze starego i nowego przebiegu.\n"
             "• Oddzielenie surowych tematów src/* pozwala podpiąć prawdziwe API (np. Open-Meteo) "
             "w jednym węźle, bez zmiany ani jednej linijki u 8 agentów.\n"
             "• Podgląd (smarttour/#) działa na osobnym połączeniu z brokerem - brak dublowania wiadomości.",
             size=11.5, color=TEXT)

    # Prawa polowa: Koperta JSON
    add_box(s, 8.5, 1.52, 4.28, 5.4, fill_color=WHITE, border_color=NAVY, border_pt=1.6)
    add_box(s, 8.5, 1.52, 4.28, 0.48, fill_color=NAVY, border_color=None,
            text="WSPÓLNA KOPERTA WIADOMOŚCI (JSON)", size=11.5, bold=True, color=WHITE,
            shape=MSO_SHAPE.RECTANGLE)
    pola = [
        ("from", "nadawca (np. coordinator, weather)", DANE),
        ("to", "odbiorca (np. monitor, planner)", DANE),
        ("type", "request | response | alert | replan | plan | notify", STER),
        ("correlation_id", "numer sprawy (np. run-1)", DEC),
        ("payload", "właściwe dane (ranking, alert, plan...)", GRAY_DARK),
    ]
    for i, (k, desc, acc) in enumerate(pola):
        y = 2.18 + i * 0.9
        add_box(s, 8.72, y, 1.45, 0.68, fill_color=GRAY_BG, border_color=acc,
                text=k, size=11.5, bold=True, color=acc, font=MONO)
        add_text(s, 10.28, y + 0.06, 2.35, 0.62, desc, size=11.5, color=TEXT, valign=MSO_ANCHOR.MIDDLE)

    add_notes(s,
              "Osoba 2 (1:00)\n"
              "Na jednej szynie MQTT łączymy dwa wzorce: zapytanie-odpowiedź w pipeline'ie Koordynatora "
              "oraz zdarzenia publish/subscribe dla alertów. Wspólna koperta jest kontraktem między wariantem A i B. "
              "Ważny szczegół wdrożeniowy: panel i podgląd nasłuchują smarttour/# na osobnym połączeniu, "
              "bo wspólne połączenie z agentami dublowałoby wiadomości.")

    # =========================================================================
    # SLAJD 5: Pipeline planowania (15 wiadomosci)
    # =========================================================================
    s = prs.slides.add_slide(blank)
    add_header(s, "Orkiestracja: pipeline planowania (15 wiadomości)",
               "Krok 1 jest równoległy (dane niezależne), kolejne kroki wynikają z zależności danych", 5, 2)

    # Schemat przeplywu (lewo -> prawo)
    add_box(s, 0.45, 2.55, 1.45, 1.15, fill_color=GRAY_BG, border_color=GRAY_DARK,
            text="Użytkownik\nlub Monitor\n\n(1 wiad.)", size=11.5, bold=True)
    add_arrow(s, 1.95, 2.98, 0.28, 0.26, "right", GRAY_DARK)

    add_box(s, 2.28, 2.55, 1.55, 1.15, fill_color=STER_BG, border_color=STER, border_pt=1.8,
            text="Koordynator\n\nstart +\ncorrelation_id", size=11.5, bold=True, color=NAVY)

    # Krok 1 rownolegly (3 boxy)
    add_box(s, 4.18, 1.35, 2.05, 3.55, fill_color=DANE_BG, border_color=DANE, border_pt=1.5)
    add_text(s, 4.25, 1.43, 1.9, 0.32, "KROK 1 (równolegle)", size=10, bold=True, color=DANE, align=PP_ALIGN.CENTER)
    for i, nm in enumerate(["Profil\n(wagi)", "Pogoda\n(komfort 24h)", "Atrakcje\n(otwarte)"]):
        add_box(s, 4.38, 1.82 + i * 0.98, 1.65, 0.82, fill_color=WHITE, border_color=DANE,
                text=nm, size=11.5, bold=True)
    add_arrow(s, 3.87, 2.98, 0.27, 0.26, "lr", DANE)
    add_text(s, 4.25, 4.68, 1.9, 0.22, "3 req + 3 res = 6", size=9.5, bold=True, color=DANE, align=PP_ALIGN.CENTER)

    # Kroki 2, 3, 4, 5
    kroki = [
        ("KROK 2", "Tłum i\nTransport", "obłożenie +\nczasy przejść", "2 wiad.", DANE_BG, DANE),
        ("KROK 3", "Rekomendacje", "ranking\ngodzinowy", "2 wiad.", DEC_BG, DEC),
        ("KROK 4", "Planowanie", "harmonogram\n+ fixed", "2 wiad.", DEC_BG, DEC),
        ("KROK 5", "Publikacja", "plan + notify\n+ metryki", "2 wiad.", STER_BG, STER),
    ]
    x0 = 6.56
    for i, (k, nm, sub, cnt, bgc, bdc) in enumerate(kroki):
        x = x0 + i * 1.62
        add_arrow(s, x - 0.28, 2.98, 0.24, 0.26, "right", bdc)
        add_box(s, x, 2.15, 1.36, 1.95, fill_color=bgc, border_color=bdc, border_pt=1.6)
        add_text(s, x + 0.05, 2.22, 1.26, 0.25, k, size=9.5, bold=True, color=bdc, align=PP_ALIGN.CENTER)
        add_text(s, x + 0.05, 2.52, 1.26, 0.55, nm, size=11.5, bold=True, color=NAVY, align=PP_ALIGN.CENTER)
        add_text(s, x + 0.05, 3.12, 1.26, 0.52, sub, size=10, color=MUTED, align=PP_ALIGN.CENTER)
        add_text(s, x + 0.05, 3.76, 1.26, 0.25, cnt, size=9.5, bold=True, color=bdc, align=PP_ALIGN.CENTER)

    # Pasek podsumowania
    add_box(s, 0.45, 5.18, 12.42, 0.45, fill_color=NAVY, border_color=None,
            text="Łącznie:  1 (start) + 6 (krok 1 równoległy) + 2 (Tłum) + 2 (Rekomendacje) + 2 (Planowanie) + 2 (plan + notify)  =  15 wiadomości",
            size=12, bold=True, color=WHITE)

    # 3 uzasadnienia
    uzas = [
        ("Dlaczego krok 1 równolegle?", "Profil, Pogoda i Atrakcje nie zależą od siebie - Koordynator zbiera je naraz i czeka na komplet."),
        ("Dlaczego dalej sekwencyjnie?", "Tłum potrzebuje listy otwartych atrakcji, Rekomendacje kompletu danych, a Planowanie rankingu i czasów przejść."),
        ("Zysk architektoniczny", "Stała, przewidywalna kolejność ułatwia diagnostykę, pomiar czasu (metryki) i porównanie z Wariantem B."),
    ]
    for i, (t, d) in enumerate(uzas):
        x = 0.45 + i * 4.2
        add_box(s, x, 5.82, 4.02, 1.28, fill_color=WHITE, border_color=BORDER)
        add_text(s, x + 0.15, 5.9, 3.72, 0.3, t, size=12.5, bold=True, color=NAVY)
        add_text(s, x + 0.15, 6.24, 3.72, 0.78, d, size=11, color=MUTED)

    add_notes(s,
              "Osoba 2 (1:10)\n"
              "Jedno kliknięcie 'Zaplanuj dzień' to dokładnie 15 wiadomości zawsze w tej samej kolejności. "
              "Krok 1 jest równoległy, a kolejne wynikają wprost z zależności danych. Dzięki temu łatwo "
              "zdebugować dowolny etap i uczciwie zmierzyć czas działania w porównaniu z LLM.")

    # =========================================================================
    # SLAJD 6: Proaktywnosc - petla zdarzen i Monitor
    # =========================================================================
    s = prs.slides.add_slide(blank)
    add_header(s, "Proaktywność: pętla zdarzeń i rola Monitora",
               "Planowanie na żądanie i automatyczna reakcja używają tego samego pipeline'u - różni je tylko inicjator", 6, 2)

    # Gorny schemat petli
    add_box(s, 0.55, 1.32, 1.95, 1.15, fill_color=GRAY_BG, border_color=GRAY_DARK,
            text="Zmiana w świecie\nsmarttour/src/*", size=11.5, bold=True)
    add_arrow(s, 2.56, 1.78, 0.28, 0.25, "right", GRAY_DARK)

    add_box(s, 2.9, 1.32, 2.1, 1.15, fill_color=DANE_BG, border_color=DANE, border_pt=1.5,
            text="Agent danych\nsprawdza próg\n-> */alert", size=11.5, bold=True)
    add_arrow(s, 5.06, 1.78, 0.28, 0.25, "right", DANE)

    # Decyzja Monitora
    add_box(s, 5.4, 1.22, 2.35, 1.35, fill_color=STER_BG, border_color=STER, border_pt=2.0,
            text="MONITOR\nCzy alert dotyczy\nplanu lub profilu?", size=12, bold=True, color=NAVY)

    # Galaz NIE (w dol)
    add_arrow(s, 6.45, 2.62, 0.25, 0.32, "down", GRAY_DARK)
    add_box(s, 5.32, 3.0, 2.5, 0.65, fill_color=GRAY_BG, border_color=GRAY_DARK,
            text="NIE -> ignoruje (brak spamu)\n(tylko 2 wiadomości)", size=10.5, bold=True, color=GRAY_DARK)

    # Galaz TAK (w prawo)
    add_arrow(s, 7.82, 1.78, 0.35, 0.25, "right", STER)
    add_text(s, 7.8, 1.48, 0.45, 0.25, "TAK", size=9.5, bold=True, color=STER, align=PP_ALIGN.CENTER)

    add_box(s, 8.22, 1.32, 2.15, 1.15, fill_color=WARN_BG, border_color=WARN_BD, border_pt=1.6,
            text="monitor/replan\npowód, od kiedy,\nzamrożone (fixed)", size=11, bold=True, color=WARN_TXT)
    add_arrow(s, 10.43, 1.78, 0.28, 0.25, "right", STER)

    add_box(s, 10.76, 1.32, 2.02, 1.15, fill_color=DEC_BG, border_color=DEC, border_pt=1.6,
            text="Koordynator\nten sam pipeline\ndla reszty dnia\n(17 wiad.)", size=11, bold=True, color=NAVY)

    # Dolna tabela 8 dzialan proaktywnych
    add_text(s, 0.55, 3.85, 12.2, 0.3, "8 DZIAŁAŃ PROAKTYWNYCH OPARTYCH NA JEDNYM MECHANIZMIE",
             size=11.5, bold=True, color=MUTED)
    add_table(
        s, 0.55, 4.18, 12.23, 2.25,
        headers=["Źródło alertu", "Zdarzenia (8)", "Warunek reakcji Monitora", "Efekt dla użytkownika"],
        rows=[
            ["Pogoda", "deszcz, upał, smog, silny wiatr", "w planie jest plener w czasie alertu", "zamiana na wnętrza lub przesunięcie po upale"],
            ["Pogoda", "dobra pogoda plażowa (24-30°C)", "w planie nie ma jeszcze plaży", "propozycja Plaża Brzeźno po południu"],
            ["Tłum i Transport", "duże obłożenie (>= 85%)", "przeciążona atrakcja jest w planie", "zamiana na mniej oblegane miejsce"],
            ["Atrakcje", "zamknięcie atrakcji", "zamknięta atrakcja jest w planie", "przeliczenie reszty dnia bez niej"],
            ["Atrakcje", "nowe wydarzenie (np. festiwal)", "waga typu wydarzenia w profilu >= 0,6", "dodanie do planu (Para) lub cisza (Rodzina)"],
        ],
        col_widths=[1.85, 3.1, 3.55, 3.73], font_size=10.8
    )

    add_box(s, 0.55, 6.6, 12.23, 0.48, fill_color=DEC_BG, border_color=DEC,
            text="+ Działanie stałe (bez alertu): rozpraszanie ruchu po mieście wynika ze składnika (1 - tłok) w ocenie każdej atrakcji.",
            size=11.5, bold=True, color=NAVY)

    add_notes(s,
              "Osoba 2 (1:20)\n"
              "Najważniejszy punkt architektoniczny proaktywności: nie budowaliśmy osobnego algorytmu do poprawek. "
              "Monitor filtruje szum, zamraża odbyte punkty sprzed zmiany i uruchamia ten sam pipeline Koordynatora. "
              "Ten sam festiwal daje przeplanowanie dla Pary i ciszę dla Rodziny.")

    # =========================================================================
    # SLAJD 7: Logika decyzyjna bez LLM
    # =========================================================================
    s = prs.slides.add_slide(blank)
    add_header(s, "Logika decyzyjna w Wariancie A (bez LLM)",
               "Proste, deterministyczne reguły i jeden wzór oceny - łatwe do wytłumaczenia i uczciwy baseline dla LLM", 7, 3)

    karty = [
        ("1. Agenci danych (progi i estymacja)", DANE, DANE_BG,
         "Pogoda (progi alertów):\n"
         "• opady >= 60%, temp >= 30°C\n"
         "• smog PM10 >= 100, wiatr >= 50 km/h\n"
         "• komfort pleneru 0-1 per godzina\n\n"
         "Tłum i Transport:\n"
         "• obłożenie 0-1 (alert >= 0,85)\n"
         "• czas przejścia z odległości (× 1,3):\n"
         "  pieszo <= 2,5 km, dalej komunikacja",
         "Dlaczego tak? Progi są jawne, mierzalne i łatwe do przetestowania."),
        ("2. Rekomendacje (wzór oceny)", DEC, DEC_BG,
         "Ocena atrakcji na każdą godzinę:\n\n"
         "ocena = waga × pogoda × (1 − tłok)\n\n"
         "• pod dachem: stałe dopasowanie 0,8\n"
         "• w plenerze: komfort od Pogody\n"
         "• pogoda plażowa: plaża = 1,0\n"
         "• składnik (1 − tłok) naturalnie\n"
         "  rozprasza ruch w mieście",
         "Dlaczego tak? Jeden wzór łączy 3 kryteria bez czarnej skrzynki."),
        ("3. Planowanie (algorytm zachłanny)", STER, STER_BG,
         "Układanie harmonogramu 10:00-18:00:\n\n"
         "• zachowuje punkty sprzed zmiany (fixed)\n"
         "• krok po kroku wybiera najlepszą\n"
         "  wykonalną atrakcję\n"
         "• ocena wizyty = najgorsza godzina\n"
         "  w jej trakcie (chroni przed deszczem)\n"
         "• kara −0,1 za każde 10 min dojścia\n"
         "• próg odcięcia: < 0,15",
         "Dlaczego tak? Działa w kilka ms, nigdy nie łamie godzin otwarcia."),
    ]
    for i, (head, acc, bgc, body, why) in enumerate(karty):
        x = 0.55 + i * 4.15
        add_box(s, x, 1.28, 3.95, 4.45, fill_color=WHITE, border_color=acc, border_pt=1.6)
        add_box(s, x, 1.28, 3.95, 0.52, fill_color=bgc, border_color=None,
                text=head, size=13, bold=True, color=acc, shape=MSO_SHAPE.RECTANGLE)
        add_text(s, x + 0.18, 1.92, 3.6, 2.85, body, size=12, color=TEXT)
        add_box(s, x + 0.14, 4.82, 3.67, 0.78, fill_color=GRAY_BG, border_color=None,
                text=why, size=11, bold=True, color=NAVY, align=PP_ALIGN.LEFT)

    # Dolny przyklad liczbowy
    add_box(s, 0.55, 5.95, 12.23, 1.12, fill_color=NAVY, border_color=None)
    add_text(s, 0.8, 6.04, 11.7, 0.28, "PRZYKŁAD DZIAŁANIA WZORU (PROFIL: RODZINA, WAGA HISTORII = 0,8)",
             size=10.5, bold=True, color=RGBColor(0xFA, 0xCC, 0x15))
    add_text(s, 0.8, 6.38, 11.7, 0.55,
             "Westerplatte w słońcu:  0,8 × 0,95 × 0,8 = 0,61  (wygrywa)     |     "
             "Westerplatte w deszczu:  0,8 × 0,15 × 0,8 = 0,10  (wypada < 0,15)     |     "
             "ECS pod dachem:  0,8 × 0,80 × 0,8 = 0,51  (wchodzi)",
             size=13, bold=True, color=WHITE)

    add_notes(s,
              "Osoba 3 (1:00)\n"
              "W Wariancie A nie ma magii: trzy proste mechanizmy - progi, wzór z rozpraszaniem ruchu i algorytm "
              "zachłanny. Najważniejszy detal w Planowaniu: liczy się najgorsza godzina w trakcie wizyty, "
              "więc system nie wyśle nikogo na plener, który zacznie się w słońcu, a skończy w ulewie.")

    # =========================================================================
    # SLAJD 8: Decyzje architektoniczne i kompromisy (Trade-offs)
    # =========================================================================
    s = prs.slides.add_slide(blank)
    add_header(s, "Kluczowe decyzje architektoniczne i kompromisy",
               "Dlaczego wybraliśmy takie rozwiązania, a nie bardziej złożone alternatywy (Trade-offs)", 8, 3)

    add_table(
        s, 0.55, 1.25, 12.23, 5.05,
        headers=["Obszar", "Nasz wybór", "Odrzucona alternatywa", "Uzasadnienie decyzji"],
        rows=[
            ["Komunikacja", "Broker MQTT + wspólna koperta", "Bezpośrednie wywołania / REST",
             "Luźne powiązanie; podmiana pojedynczego agenta na LLM bez zmian w reszcie"],
            ["Orkiestracja", "Stały pipeline w Koordynatorze", "Pełna choreografia (autonomia)",
             "Przewidywalność, łatwa diagnostyka, kontrola nad 15 wiadomościami"],
            ["Proaktywność", "Monitor jako filtr + ten sam pipeline", "Osobny algorytm / Plan B z góry",
             "Mniej kodu do utrzymania, brak zbędnych powiadomień (filtrowanie kontekstu)"],
            ["Planowanie", "Algorytm zachłanny", "Solver optymalizacyjny (TSP / ILP)",
             "10 atrakcji, kilka ms, zero naruszeń okien czasowych, czytelny baseline dla LLM"],
            ["Czas symulacji", "Zdarzenia z wpisaną godziną", "Zegar symulacji w tle",
             "100% powtarzalności wyników w testach i demo bez czekania na tiki zegara"],
            ["Źródła danych", "Symulator na surowych src/*", "Dane zaszyte w agentach decyzji",
             "Gotowość na prawdziwe API (np. Open-Meteo) bez dotykania logiki agentów"],
            ["Warstwa UI", "Cienki panel HTML na MQTT", "Logika w ciężkim dashboardzie",
             "Zero zewnętrznych paczek w Dockerze; ten sam panel obsłuży Wariant B"],
        ],
        col_widths=[1.75, 2.85, 2.85, 4.78], font_size=11
    )

    add_box(s, 0.55, 6.48, 12.23, 0.62, fill_color=WARN_BG, border_color=WARN_BD, border_pt=1.4,
            text="Świadomy koszt: plan zachłanny nie jest globalnie optymalny, a Koordynator jest centralnym punktem sterowania "
                 "(w skali miasta: wiele bezstanowych instancji partycjonowanych po user_id w temacie MQTT).",
            size=11.5, bold=True, color=WARN_TXT)

    add_notes(s,
              "Osoba 3 (1:20)\n"
              "To podsumowanie naszych decyzji projektowych. W każdym punkcie wybieraliśmy rozwiązanie prostsze, "
              "które da się w pełni wytłumaczyć i porównać z wariantem LLM. Znamy też koszt tych wyborów - "
              "np. brak globalnej optymalności czy pojedynczy Koordynator, który w produkcji skalowalibyśmy po user_id.")

    # =========================================================================
    # SLAJD 9: Weryfikacja, ograniczenia, most do Czesci 2 -> Demo
    # =========================================================================
    s = prs.slides.add_slide(blank)
    add_header(s, "Weryfikacja, ograniczenia i most do Części 2 (LLM)",
               "Wariant A jest kompletny i zmierzony - stanowi punkt odniesienia dla Wariantu B", 9, 3)

    # Lewa polowa: weryfikacja + ograniczenia
    add_text(s, 0.55, 1.18, 6.2, 0.28, "ZWERYFIKOWANE SCENARIUSZE (16/16 ZGODNYCH)", size=11, bold=True, color=DANE)
    add_table(
        s, 0.55, 1.48, 6.25, 2.8,
        headers=["Scenariusz", "Rodzina", "Para"],
        rows=[
            ["Deszcz / smog / wiatr 12:00", "wypada Długi Targ", "Park -> Bazylika"],
            ["Upał 12:00-16:00", "Długi Targ na 16:40", "plener po 16:00"],
            ["Pogoda plażowa 13:00", "Plaża + Park po poł.", "bez zmian (jest plaża)"],
            ["Tłok w Hali / Żuraw zamkn.", "punkt wypada", "Hala -> Długi Targ"],
            ["Festiwal 14:00-18:00", "bez zmian (filtr)", "Festiwal o 14:20"],
        ],
        col_widths=[2.35, 1.95, 1.95], font_size=10.5
    )

    add_box(s, 0.55, 4.45, 6.25, 1.45, fill_color=WHITE, border_color=BORDER)
    add_text(s, 0.72, 4.54, 5.9, 0.28, "ZNANE OGRANICZENIA WARIANTU A (MÓWIMY WPROST)", size=10.5, bold=True, color=STER)
    add_text(s, 0.72, 4.84, 5.9, 1.0,
             "• Algorytm zachłanny nie cofa decyzji (np. po deszczu Rodzina kończy o 16:30).\n"
             "• Idealna pogoda plażowa daje plaży ocenę 1,0 niezależnie od profilu.\n"
             "• Profile na sztywno (2), dane symulowane, brak timeoutu w Koordynatorze.",
             size=11, color=MUTED)

    # Prawa polowa: Most do Wariantu B
    add_box(s, 7.05, 1.48, 5.73, 4.42, fill_color=DEC_BG, border_color=DEC, border_pt=1.6)
    add_text(s, 7.25, 1.6, 5.3, 0.32, "MOST DO CZĘŚCI 2: WARIANT B (LLM)", size=12.5, bold=True, color=DEC)
    add_box(s, 7.25, 2.02, 5.33, 1.15, fill_color=WHITE, border_color=DEC, align=PP_ALIGN.LEFT,
            text="ZOSTAJE BEZ ZMIAN:\nBroker Mosquitto, tematy smarttour/..., koperta JSON,\nKoordynator, 3 agentów danych, panel HTML i 16 scenariuszy.",
            size=11, color=TEXT)
    add_box(s, 7.25, 3.3, 5.33, 1.2, fill_color=WHITE, border_color=STER, align=PP_ALIGN.LEFT,
            text="PODMIENIAMY NA LLM (LangGraph + Python):\nProfil (język naturalny), Rekomendacje (uzasadnienia),\nPlanowanie (kolejność dnia) i Monitor - z fallbackiem do reguł A.",
            size=11, color=TEXT)
    add_box(s, 7.25, 4.62, 5.33, 1.1, fill_color=WHITE, border_color=DANE, align=PP_ALIGN.LEFT,
            text="KRYTERIA PORÓWNANIA A vs B:\nNaruszenia ograniczeń, łączny czas przejść, czas odpowiedzi (ms),\nkoszt wywołań, powtarzalność i jakość uzasadnień.",
            size=11, color=TEXT)

    # Dolny pasek: przejscie do Demo
    add_box(s, 0.55, 6.12, 12.23, 0.95, fill_color=NAVY, border_color=None)
    add_text(s, 0.8, 6.22, 11.7, 0.28, "ZARAZ NA ŻYWO: DEMO SMARTTOUR V1 (3-4 MINUTY)",
             size=11, bold=True, color=RGBColor(0xFA, 0xCC, 0x15))
    add_text(s, 0.8, 6.55, 11.7, 0.38,
             "1. Personalizacja (Rodzina vs Para)    ->    2. Proaktywność (Deszcz 12:00)    ->    "
             "3. Filtr Monitora (Festiwal)    ->    4. Podgląd zakładek Node-RED",
             size=13.5, bold=True, color=WHITE)

    add_notes(s,
              "Osoba 3 (1:10)\n"
              "Wszystkie 16 scenariuszy sprawdziliśmy automatycznie. Mówimy wprost o ograniczeniach wariantu A - "
              "bo to dokładnie te miejsca, w których ciekawie będzie porównać go z LLM w Części 2. "
              "Teraz przejdziemy do krótkiego pokazu na żywo w naszym panelu i w Node-RED.")

    prs.save(OUT)
    print("OK:", OUT, "| slajdow:", len(prs.slides))


if __name__ == "__main__":
    build()
