# Ashen Bastion — текущее состояние
Дата: 26.12.2026. Фаза: стабилизация и интеграция.
## База
- main на момент проверки: 8e9255849804e1212563e5ebd52a8f9fce68953e (Battlefield First + HD Ambient по отчётам).
- develop: Pixel Clarity 4.4 интегрирован PR #9, merge SHA 4a6ccb7d58825044f2f115ab96805825c6420070; index.html проверен по blob 7e0c468fbecf4839e06c47910c7214d69c45bd47.
- Кандидат QA 4.4: 8b715276fd05e059700d2dab0ca3704c7ee85415, feature/enemy-art-pixel-clarity-44. Один коммит поверх main; index.html +237/-5 по проверке GitHub.
## Направления
| Направление | Состояние | Задача |
|---|---|---|
| UI/UX Battlefield First 4.2 | Уже в main, полноценное QA не завершено | [AB-001 #6](https://github.com/alisher0806/ashen-bastion/issues/6) |
| HD Ambient | Уже в main, 14/14 локаций по отчёту; реальный FPS и визуальное QA не подтверждены | [AB-002 #7](https://github.com/alisher0806/ashen-bastion/issues/7) |
| Pixel Clarity 4.4 | Интегрирован в develop, 60 моделей врагов, 20 боссов, 12 моделей толп, 184 кадра по отчёту; браузерный QA актуального SHA не завершён | QA #6/#7 |
| Living Horde | В разработке, финальный отчёт и утверждение не получены | [AB-003 #8](https://github.com/alisher0806/ashen-bastion/issues/8) |
## Ветки
ui/battlefield-first и feature/scenery-hd-ambient совпадали с main; повторный merge не нужен. feature/approved-pixel-roster-43 (+1/-2) устарела, PR #5 открыт и mergeable=false при проверке. balance/v3-1-adaptive (+1/-49) не объединять до отдельного аудита.
## Ворота релиза
QA #6/#7 и проверка diff кандидата; устранение блокирующих дефектов отдельными задачами; интеграция в develop по согласованию Master; повторное QA итогового SHA; утверждение владельцем перед main. Living Horde отдельно. Рефакторинг только после стабилизации и отдельного решения.
## Риски
Монолит index.html, общие функции Canvas, старые сохранения, FPS/память (фоновые текстуры по отчёту ~14,5 МиБ против ~3,6), непроверенные мобильные сценарии. Состояние кода проверено по GitHub compare; браузерное QA Master не проводил.

## Интеграция и хостинг
- 26.12: PR #9 объединён только в develop. Добавлен workflow Integration smoke QA для запуска точного HTML в Chromium; результат пока не подтверждён. Полные QA #6/#7 остаются открытыми.
- Production: https://ashen-bastion.netlify.app/ (ссылка владельца). Связь с main и настройки Netlify не подтверждены; production-деплой не выполнялся. Living Horde не включён.
