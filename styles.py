# 30 стилей субтитров, номер = место в списке. Ключи шрифтов: os7/os4 = Open Sans Bold/Regular, mNNN = Montserrat, остальное - системные шрифты macOS.
# Новый стиль добавляй в конец, чтобы старые номера не сдвинулись.
ACID = "#C8FF1A"
STYLES = [
 {'name': 'Open Sans, две строки', 'a': 'os7', 'b': 'os4'},  # 1
 {'name': 'Avenir с мягким овалом', 'a': 'avb', 'b': 'avr', 'size': 52, 'oval': True},  # 2
 {'name': 'Чёрные пилюли, караоке', 'a': 'm700', 'b': 'm700', 'dimb': 0.55, 'box': ('#0E0C0A', 235, 22), 'sh': 0, 'size': 54},  # 3
 {'name': 'Чёрные блоки слева', 'a': 'hnb', 'b': 'hn', 'align': 'left', 'box': ('#0A0A0A', 230, 6), 'sh': 0, 'size': 58},  # 4
 {'name': 'Montserrat, вторая строка серая', 'a': 'm700', 'b': 'm500', 'dimb': 0.55},  # 5
 {'name': 'Крупный Montserrat', 'a': 'm800', 'b': 'm500', 'size': 66},  # 6
 {'name': 'Кислотное слово', 'a': 'os7', 'b': 'os4', 'hl': True},  # 7
 {'name': 'Слово на кислотной плашке', 'a': 'os7', 'b': 'os4', 'hl': True, 'hlbox': '#C8FF1A'},  # 8
 {'name': 'Капс с кислотным словом', 'a': 'm800', 'b': 'm500', 'upper': True, 'size': 50, 'hl': True},  # 9
 {'name': 'Georgia, курсив', 'a': 'gei', 'b': 'ge', 'dimb': 0.7, 'size': 60},  # 10
 {'name': 'Кислотная черта, Helvetica', 'a': 'hnb', 'b': 'hn', 'under': True, 'size': 58},  # 11
 {'name': 'Серебряный градиент', 'a': 'm800', 'b': 'm500', 'tg': ('#FFFFFF', '#A9AFB8')},  # 12
 {'name': 'Маленький Montserrat', 'a': 'm600', 'b': 'm400', 'size': 46},  # 13
 {'name': 'Тонкая Helvetica', 'a': 'hnl', 'b': 'hnl', 'dimb': 0.7, 'size': 60, 'sh': 170},  # 14
 {'name': 'Тонкий PT Serif', 'a': 'se', 'b': 'se', 'dimb': 0.7, 'size': 58},  # 15
 {'name': 'Капс с разрядкой', 'a': 'avb', 'b': 'avr', 'upper': True, 'size': 44, 'track': 4},  # 16
 {'name': 'Helvetica слева', 'a': 'hnb', 'b': 'hn', 'align': 'left', 'size': 60},  # 17
 {'name': 'Кислотная черта, Montserrat', 'a': 'm700', 'b': 'm400', 'under': True, 'size': 54},  # 18
 {'name': 'Жирный Avenir, караоке', 'a': 'avd', 'b': 'avd', 'dimb': 0.5, 'size': 58},  # 19
 {'name': 'DIN узкий, капс', 'a': 'din', 'b': 'din', 'dimb': 0.7, 'upper': True, 'size': 84, 'lh': 1.0},  # 20
 {'name': 'DIN Alternate', 'a': 'dina', 'b': 'dina', 'dimb': 0.7, 'size': 62},  # 21
 {'name': 'Helvetica узкая, капс', 'a': 'hncb', 'b': 'hncb', 'dimb': 0.7, 'upper': True, 'size': 70, 'lh': 1.0},  # 22
 {'name': 'Helvetica узкая, крупная', 'a': 'hnc', 'b': 'hnc', 'dimb': 0.7, 'size': 76, 'lh': 1.0},  # 23
 {'name': 'Futura', 'a': 'fu', 'b': 'fu', 'dimb': 0.7, 'size': 58},  # 24
 {'name': 'PT Serif', 'a': 'seb', 'b': 'se', 'size': 60},  # 25
 {'name': 'Baskerville', 'a': 'bkb', 'b': 'bk', 'size': 64},  # 26
 {'name': 'Charter', 'a': 'chb', 'b': 'ch', 'size': 60},  # 27
 {'name': 'Iowan, курсив', 'a': 'ioi', 'b': 'ioi', 'dimb': 0.7, 'size': 64},  # 28
 {'name': 'Одно слово кислотным курсивом', 'a': 'hnm', 'b': 'hn', 'hl': True, 'hlf': 'gei'},  # 29
 {'name': 'Большой Open Sans', 'a': 'os7', 'b': 'os4', 'size': 70},  # 30
]
