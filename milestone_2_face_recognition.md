# Milestone 2 -- Moduł rozpoznawania twarzy (Face Recognition PoC)

## 1. Cel milestone'u

Celem Milestone 2 jest przygotowanie działającego, samodzielnego modułu
biometrycznego rozpoznawania twarzy. Moduł ma umożliwiać:

1.  Pobieranie obrazu z kamery w czasie rzeczywistym.
2.  Wykrywanie twarzy na obrazie z kamery.
3.  Rejestrowanie jednego użytkownika poprzez wykonanie serii próbek
    twarzy.
4.  Generowanie embeddingów twarzy na podstawie zarejestrowanych próbek.
5.  Utworzenie i zapisanie wzorca referencyjnego użytkownika.
6.  Ponowne pobieranie obrazu i porównywanie twarzy z zapisanym wzorcem.
7.  Prezentowanie wyniku podobieństwa oraz decyzji o zgodności.
8.  Udostępnienie prostego interfejsu debugowego z podglądem kamery i
    dwoma przyciskami.

Milestone jest wersją PoC. Nie należy na tym etapie integrować modułu z
jądrem kryptograficznym, zarządzaniem sejfami ani docelowym systemem
uwierzytelniania.

## 2. Zakres i ograniczenia

### W zakresie

-   Obsługa jednej kamery.
-   Obsługa jednego zarejestrowanego użytkownika.
-   Detekcja twarzy i generowanie embeddingów.
-   Rejestracja wzorca na podstawie wielu próbek.
-   Weryfikacja twarzy na podstawie nowego obrazu z kamery.
-   Lokalny zapis i odczyt wzorca referencyjnego.
-   Prosty interfejs debugowy.
-   Podstawowa obsługa błędów i komunikaty dla użytkownika.

### Poza zakresem

-   Integracja z modułem kryptograficznym.
-   Szyfrowanie embeddingów i wzorca referencyjnego.
-   Integracja z sejfami i ich odblokowywaniem.
-   Rozpoznawanie wielu użytkowników.
-   Rozpoznawanie głosu i MFA.
-   Docelowe GUI aplikacji.
-   Zaawansowane zabezpieczenia przed spoofingiem i atakami
    prezentacyjnymi (PAD).
-   Trenowanie własnego modelu.
-   Statystyczna kalibracja wyniku podobieństwa jako prawdopodobieństwa
    tożsamości.

## 3. Przyjęty stos technologiczny

  -----------------------------------------------------------------------
  Technologia                         Zastosowanie
  ----------------------------------- -----------------------------------
  Python                              Implementacja modułu

  OpenCV (`opencv-python`)            Pobieranie obrazu z kamery i
                                      obsługa klatek

  InsightFace                         Detekcja twarzy i generowanie
                                      embeddingów

  ArcFace                             Model/metoda rozpoznawania twarzy
                                      wykorzystywana do tworzenia
                                      embeddingów

  ONNX Runtime                        Lokalna inferencja modelu ONNX

  NumPy                               Przetwarzanie embeddingów i
                                      obliczanie podobieństwa

  PySide6                             Prosty interfejs debugowy
  -----------------------------------------------------------------------

### Decyzja dotycząca pipeline'u

W tym PoC należy wykorzystać `InsightFace FaceAnalysis` jako wspólny
pipeline detekcji twarzy i ekstrakcji cech. Komponent ten udostępnia
wykrywanie twarzy, punkty charakterystyczne oraz embedding
rozpoznawania.

Nie należy równolegle implementować drugiego detektora w MediaPipe. W
tym wariancie byłoby to dublowanie funkcjonalności i wymagałoby
dodatkowego przetwarzania oraz dopasowywania punktów charakterystycznych
do wejścia modelu ArcFace.

Plik `detector.py` pozostaje w architekturze i odpowiada za wywołanie
detekcji udostępnianej przez InsightFace. Plik `recognizer.py` odpowiada
za pobranie i zwrócenie embeddingu wygenerowanego przez model
rozpoznawania.

Model powinien być uruchamiany lokalnie przez ONNX Runtime. Nie należy
dodawać PyTorch do implementacji tego pipeline'u.

## 4. Architektura modułu

Docelowa struktura:

``` text
modules/
└── biometric/
    ├── __init__.py
    └── face/
        ├── __init__.py
        ├── camera.py
        ├── detector.py
        ├── recognizer.py
        ├── enrollment.py
        ├── verifier.py
        ├── template_store.py
        └── face_manager.py

data/
└── face/
    └── reference_embedding.npy

debug_face.py
```

Jeżeli istniejąca struktura projektu różni się od powyższej, należy
zachować istniejące katalogi i dostosować ścieżki bez tworzenia
duplikatów. Nie należy przenosić ani modyfikować niezwiązanych modułów.

### Odpowiedzialność komponentów

-   `camera.py` -- uruchamianie kamery, pobieranie klatek, zwalnianie
    zasobów.
-   `detector.py` -- inicjalizacja InsightFace i wykrywanie twarzy na
    klatce.
-   `recognizer.py` -- pobieranie embeddingu twarzy z wyniku analizy
    InsightFace.
-   `enrollment.py` -- zbieranie próbek i tworzenie wzorca
    referencyjnego.
-   `verifier.py` -- porównywanie embeddingów i wyznaczanie wyniku
    podobieństwa.
-   `template_store.py` -- lokalny zapis i odczyt wzorca NumPy.
-   `face_manager.py` -- koordynowanie rejestracji i weryfikacji.
-   `debug_face.py` -- uruchamianie interfejsu testowego.

Komponenty powinny mieć jasno rozdzielone odpowiedzialności. Nie należy
umieszczać całej logiki w `face_manager.py` ani w pliku interfejsu.

## 5. Obsługa kamery i podgląd obrazu

Klasa `Camera` powinna:

-   Otwierać domyślne urządzenie kamery za pomocą OpenCV.
-   Udostępniać metodę pobierającą kolejną klatkę.
-   Informować o błędzie, jeśli kamera nie może zostać uruchomiona lub
    nie zwraca obrazu.
-   Udostępniać metodę zatrzymującą przechwytywanie i zwalniającą
    zasoby.
-   Zapewniać bezpieczne zwolnienie kamery również przy zamykaniu okna
    lub wystąpieniu wyjątku.

Podgląd obrazu powinien być aktualizowany cyklicznie. Odczyt kamery i
analiza obrazu nie mogą trwale blokować głównego wątku GUI. Należy
wykorzystać mechanizm wątków i sygnałów PySide6, jeśli jest potrzebny do
płynnego działania interfejsu.

## 6. Detekcja i generowanie embeddingów

### Detekcja

Dla każdej analizowanej klatki:

1.  Przekaż obraz do pipeline'u InsightFace.
2.  Sprawdź, czy wykryto twarz.
3.  Jeśli nie wykryto twarzy, zwróć jednoznaczny wynik informujący o jej
    braku.
4.  Jeśli wykryto więcej niż jedną twarz, nie wybieraj przypadkowej --
    zgłoś stan niejednoznaczny i poproś o pozostawienie jednej osoby w
    kadrze.
5.  Jeśli wykryto dokładnie jedną twarz, udostępnij wynik detekcji
    kolejnemu komponentowi.

### Generowanie embeddingu

-   Wykorzystaj embedding zwrócony przez model rozpoznawania
    InsightFace/ArcFace.
-   Przed użyciem sprawdź, czy embedding istnieje i ma poprawny kształt.
-   Pracuj na wektorach NumPy.
-   Znormalizuj embedding L2 przed zapisem i porównywaniem, jeżeli nie
    jest już znormalizowany.
-   Nie generuj embeddingu z klatki, na której nie wykryto dokładnie
    jednej twarzy.

Embedding jest wektorem cech wykorzystywanym do porównywania twarzy. Nie
należy utożsamiać go ze zdjęciem ani z prawdopodobieństwem tożsamości.

## 7. Rejestracja użytkownika (enrollment)

Rejestracja ma być dostępna przez przycisk **„Rejestruj"**.

### Procedura

1.  Użytkownik uruchamia rejestrację.
2.  Aplikacja informuje, że rozpoczyna zbieranie próbek.
3.  Moduł pobiera kolejne klatki z kamery.
4.  Dla każdej klatki sprawdza, czy widoczna jest dokładnie jedna twarz.
5.  Dla poprawnej klatki generuje embedding.
6.  Zbiera 20 poprawnych embeddingów.
7.  Odrzuca klatki bez twarzy, z wieloma twarzami lub z niepoprawnym
    wynikiem detekcji.
8.  Po zebraniu próbek oblicza wzorzec referencyjny.
9.  Zapisuje wzorzec w `data/face/reference_embedding.npy`.
10. Informuje użytkownika o zakończeniu rejestracji.

### Liczba próbek i tworzenie wzorca

W pierwszej wersji należy przyjąć **20 poprawnych próbek**. Nie oznacza
to pobrania 20 kolejnych niemal identycznych klatek w bardzo krótkim
czasie. Próbki powinny być zbierane z niewielkimi odstępami, aby
ograniczyć duplikowanie niemal identycznych obrazów.

W miarę możliwości użytkownik powinien podczas rejestracji wykonać
niewielkie, naturalne zmiany ustawienia głowy i mimiki oraz zachować
różne, ale typowe warunki oświetleniowe.

Wzorzec referencyjny należy utworzyć przez:

1.  Znormalizowanie każdego embeddingu.
2.  Obliczenie średniej arytmetycznej embeddingów.
3.  Ponowną normalizację otrzymanego wektora.

Wynikiem jest jeden wzorzec referencyjny użytkownika.

Jeżeli nie uda się zebrać wymaganej liczby poprawnych próbek,
rejestracja powinna zakończyć się czytelnym komunikatem błędu. Nie wolno
nadpisywać poprzedniego wzorca niekompletnymi danymi.

## 8. Zapis i odczyt wzorca

Klasa `FaceTemplateStore` odpowiada za lokalny zapis i odczyt wzorca.

Wymagania:

-   Wzorzec zapisuj jako plik NumPy `.npy`.
-   Domyślna lokalizacja: `data/face/reference_embedding.npy`.
-   Utwórz katalog docelowy, jeśli nie istnieje.
-   Przy odczycie sprawdź, czy plik istnieje.
-   Po odczycie sprawdź, czy dane mają oczekiwany typ i kształt.
-   Zwracaj czytelny błąd, gdy wzorzec nie istnieje lub jest
    niepoprawny.
-   Zapis powinien być wykonywany dopiero po poprawnym zakończeniu
    rejestracji.

W tym milestone nie implementuj szyfrowania ani integracji z
istniejącymi kluczami projektu.

## 9. Weryfikacja użytkownika

Weryfikacja ma być dostępna przez przycisk **„Porównaj z danymi"**.

### Procedura

1.  Sprawdź, czy istnieje zapisany wzorzec referencyjny.
2.  Jeśli go nie ma, poinformuj użytkownika, że musi najpierw
    zarejestrować twarz.
3.  Pobierz serię nowych klatek z kamery.
4.  Dla każdej klatki wymagaj dokładnie jednej wykrytej twarzy.
5.  Wygeneruj embedding dla poprawnych próbek.
6.  Zbierz **5 poprawnych embeddingów**.
7.  Oblicz średni embedding z próbek weryfikacyjnych i znormalizuj go.
8.  Porównaj go z zapisanym wzorcem za pomocą podobieństwa kosinusowego.
9.  Przedstaw wynik liczbowy oraz decyzję o zgodności.

Weryfikacja nie powinna opierać się na pojedynczej klatce, ponieważ
wynik może być niestabilny ze względu na oświetlenie, ułożenie twarzy
lub jakość obrazu.

### Podobieństwo kosinusowe

Dla znormalizowanych wektorów można wykorzystać:

``` python
similarity = np.dot(embedding, reference_embedding)
```

Wartość podobieństwa kosinusowego jest miarą podobieństwa wektorów, a
nie skalibrowanym prawdopodobieństwem, że osoba jest właścicielem
wzorca.

Jeżeli wynik ma być przedstawiany jako procent, należy nazwać go
**„wynikiem podobieństwa"**, np. `87.4%`, a nie „prawdopodobieństwem
tożsamości".

Nie należy arbitralnie zakładać, że próg 0.8 lub inna wartość jest
uniwersalnie poprawna. Próg początkowy należy ustawić jako parametr
konfiguracyjny lub stałą weryfikatora, a następnie sprawdzić empirycznie
na próbach właściciela i innych osób. Należy jasno oddzielić próg PoC od
wartości zweryfikowanej w testach.

## 10. Interfejs debugowy

Przygotuj prosty interfejs testowy w PySide6.

### Elementy interfejsu

-   Podgląd obrazu z kamery.
-   Przycisk **„Rejestruj"**.
-   Przycisk **„Porównaj z danymi"**.
-   Etykieta statusu operacji.
-   Etykieta wyniku podobieństwa i decyzji weryfikacji.
-   Informacja o postępie zbierania próbek, np. `Próbka 7/20`.

Interfejs nie musi być rozbudowany graficznie. Ma być czytelny i
umożliwiać sprawdzenie pełnego przepływu rejestracji oraz weryfikacji.

### Zachowanie interfejsu

-   Podgląd kamery działa stale, gdy aplikacja jest uruchomiona.
-   Kliknięcie „Rejestruj" uruchamia zbieranie 20 próbek.
-   Kliknięcie „Porównaj z danymi" uruchamia zbieranie 5 próbek
    weryfikacyjnych.
-   Podczas trwania operacji przyciski powinny być odpowiednio
    blokowane, aby nie uruchomić kilku operacji równocześnie.
-   Status powinien informować o braku twarzy, wykryciu wielu twarzy,
    postępie oraz wyniku operacji.
-   GUI nie może zawieszać się podczas pobierania klatek i inferencji
    modelu.
-   Zamknięcie okna musi zatrzymać kamerę i zakończyć działające
    zadania.

## 11. Obsługa sytuacji wyjątkowych

Należy obsłużyć co najmniej następujące przypadki:

-   Kamera jest niedostępna.
-   Nie można otworzyć urządzenia kamery.
-   Odczyt klatki kończy się błędem.
-   Na obrazie nie wykryto twarzy.
-   Na obrazie wykryto więcej niż jedną twarz.
-   Nie udało się wygenerować embeddingu.
-   Nie udało się zebrać wymaganej liczby próbek.
-   Wzorzec referencyjny jeszcze nie istnieje.
-   Zapis lub odczyt pliku wzorca kończy się błędem.
-   Model InsightFace nie może zostać zainicjalizowany.
-   Występuje błąd podczas weryfikacji.

Błędy powinny być przekazywane do GUI jako zrozumiałe komunikaty. Nie
należy ukrywać wyjątków ani pozostawiać aplikacji w stanie, w którym
kamera lub przyciski przestają działać bez informacji dla użytkownika.

## 12. Kryteria akceptacji milestone'u

Milestone można uznać za zrealizowany, gdy:

-   [ ] Aplikacja uruchamia kamerę i wyświetla podgląd obrazu.
-   [ ] Moduł poprawnie wykrywa brak twarzy, jedną twarz i wiele twarzy.
-   [ ] Dla poprawnej detekcji generowany jest embedding.
-   [ ] Można zarejestrować jednego użytkownika na podstawie 20
    poprawnych próbek.
-   [ ] Z 20 próbek powstaje jeden wzorzec referencyjny.
-   [ ] Wzorzec jest zapisywany lokalnie i można go ponownie odczytać po
    restarcie aplikacji.
-   [ ] Przycisk „Porównaj z danymi" uruchamia weryfikację na podstawie
    5 nowych próbek.
-   [ ] Moduł oblicza podobieństwo kosinusowe i przedstawia wynik.
-   [ ] Moduł podejmuje decyzję zgodności na podstawie skonfigurowanego
    progu.
-   [ ] Można sprawdzić zarówno pozytywny, jak i negatywny wynik
    porównania.
-   [ ] GUI pozostaje responsywne podczas operacji.
-   [ ] Kamera jest prawidłowo zwalniana po zamknięciu aplikacji.
-   [ ] Nie występuje integracja z jądrem kryptograficznym ani modułem
    sejfów.

## 13. Zalecana kolejność implementacji

Implementację należy prowadzić etapami, testując każdy komponent przed
przejściem do następnego:

1.  **Inicjalizacja modelu** -- sprawdzenie instalacji InsightFace, ONNX
    Runtime i poprawnego uruchomienia modelu lokalnie.
2.  **Kamera** -- implementacja `camera.py` i test podglądu obrazu.
3.  **Detekcja** -- implementacja `detector.py`, test wykrywania jednej,
    zerowej i wielu twarzy.
4.  **Embeddingi** -- implementacja `recognizer.py`, sprawdzenie
    wymiarów i poprawności wektorów.
5.  **Zapis wzorca** -- implementacja `template_store.py` i test
    zapisu/odczytu.
6.  **Rejestracja** -- implementacja `enrollment.py` i utworzenie wzorca
    z 20 próbek.
7.  **Weryfikacja** -- implementacja `verifier.py`, obliczanie
    podobieństwa i test progu.
8.  **Koordynacja** -- implementacja `face_manager.py`.
9.  **GUI debugowe** -- przygotowanie `debug_face.py` i integracja
    komponentów.
10. **Testy końcowe** -- test pełnego scenariusza rejestracji i
    weryfikacji, również po ponownym uruchomieniu aplikacji.

## 14. Wskazówki implementacyjne dla GitHub Copilota

-   Najpierw przeanalizuj istniejący kod i strukturę repozytorium.
-   Zachowaj istniejące nazwy plików, klas i publicznych metod, o ile
    nie ma uzasadnionej konieczności ich zmiany.
-   Nie twórz drugiej implementacji komponentu, który już istnieje.
-   Nie implementuj całego rozwiązania w jednym pliku.
-   Utrzymuj rozdział odpowiedzialności między kamerą, detekcją,
    ekstrakcją embeddingów, rejestracją, weryfikacją i zapisem wzorca.
-   Korzystaj z InsightFace i ONNX Runtime; nie dodawaj PyTorch.
-   Nie dodawaj MediaPipe do tego PoC -- detekcja jest realizowana przez
    InsightFace.
-   Nie implementuj szyfrowania ani integracji z sejfami.
-   Nie twórz fałszywych wyników ani atrap zamiast rzeczywistej
    inferencji modelu.
-   Nie przedstawiaj podobieństwa kosinusowego jako statystycznego
    prawdopodobieństwa.
-   Dodawaj obsługę błędów i testuj kolejne etapy.
-   Jeżeli pojawi się problem z API lub wersją biblioteki, sprawdź
    faktyczną zainstalowaną wersję i dokumentację zamiast zgadywać.
-   Po zakończeniu każdego etapu przedstaw krótko zmienione pliki,
    sposób uruchomienia i wynik testu.

**Oczekiwany rezultat:** samodzielnie działający moduł Face Recognition
PoC, który umożliwia rejestrację jednego użytkownika, zapis jego wzorca
biometrycznego, a następnie weryfikację kolejnych próbek twarzy z
wykorzystaniem rzeczywistego modelu rozpoznawania.
