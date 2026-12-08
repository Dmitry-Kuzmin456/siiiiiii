% Лабораторная 2. Рекомендации по базе Minecraft.
% Диалог и ответы целиком на Prolog. База — lab1/prolog/games.pl.
%
% Запуск из каталога lab2:
%   swipl -q -s recommend.pl -g start -t halt

% Русские строки в файле и во вводе читаются как UTF-8.
:- encoding(utf8).

% read_line_to_string/2 лежит в библиотеке, не в ядре Prolog.
:- use_module(library(readutil)).

% Факты и правила мира. Своих фактов о блоках и героях здесь нет.
:- consult('../lab1/prolog/games.pl').

% Точка входа: один раз показать справку, потом читать строки.
start :-
    prompt,
    loop.

% Одна итерация диалога. continue/1 решает, отвечать или выйти.
loop :-
    write('> '),
    flush_output,
    read_line_to_string(user_input, Line),
    continue(Line).

% Конец файла (Ctrl-D). Отсечение не даёт пробовать следующие правила continue.
continue(end_of_file) :-
    nl, !.
% Пустая строка или слово «выход» останавливают цикл.
continue(Line) :-
    normalize(Line, Words),
    (Words = [] ; Words = [""] ; Words = ["выход"]), !.
% Иначе печатаем рекомендацию и снова зовём loop/0.
continue(Line) :-
    normalize(Line, Words),
    recommend(Words),
    nl,
    loop.

% Текст, который виден до первого запроса.
prompt :-
    writeln('Система поддержки принятия решения'),
    writeln('База: герои, кирки, блоки и мобы Minecraft.'),
    nl,
    writeln('Доступные сущности:'),
    nl,
    entities,
    nl,
    writeln('Примеры запросов, которые вам доступны:'),
    nl,
    examples,
    nl,
    writeln('Регистр и точка, запятая, вопросительный знак на распознавание не влияют.'),
    writeln('Пустая строка или «выход» завершает работу.'),
    nl.

entities :-
    writeln('Герои: steve, alex'),
    writeln('Кирки: wooden_pickaxe, stone_pickaxe, iron_pickaxe, diamond_pickaxe'),
    writeln('Блоки: dirt, stone, wood, sand, coal_ore, iron_ore, diamond_ore, obsidian'),
    writeln('Мобы: zombie, skeleton, creeper, spider, enderman, cow, pig, sheep').

examples :-
    writeln('Хочу добыть obsidian и убить zombie.'),
    writeln('Какой киркой можно добыть obsidian?'),
    writeln('Кто может убить zombie?'),
    writeln('Какая кирка у steve?'),
    writeln('Какие блоки добывает wooden_pickaxe?'),
    writeln('Кто сильнее, steve или alex?').

% Строка целиком разбивается на слова. Знаки по краям слов отбрасываются,
% поэтому «zombie.» и «сильнее,» совпадают с шаблоном без поиска подстроки.
% string_lower/2 приводит регистр, split_string/4 режет по пробелу и табу.
% Третий аргумент — символы, которые снимаются с краёв каждого слова.
normalize(Line, Words) :-
    string_lower(Line, Lower),
    split_string(Lower, " \t", " \t.?!,", Words).

% answer/1 успешен только на одной из шести фраз. Иначе показываем примеры.
% Стрелка -> выбирает одну ветку: если цель слева верна, правая не проверяется.
recommend(Words) :-
    (   answer(Words)
    ->  true
    ;   format_hint
    ).

format_hint :-
    writeln('Строка не подходит ни под один запрос.'),
    nl,
    entities,
    nl,
    examples.

% Каждое правило answer — одна фраза целиком. Слова-константы должны совпасть,
% на месте переменной остаётся имя. Отсечение (!) не даёт искать другую фразу.
% atom_string/2 переводит строку "obsidian" в атом obsidian: в базе имена — атомы.
answer(["хочу", "добыть", Block, "и", "убить", Mob]) :- !,
    atom_string(B, Block),
    atom_string(M, Mob),
    about_block(B),
    nl,
    about_mob(M).

answer(["какой", "киркой", "можно", "добыть", Block]) :- !,
    atom_string(B, Block),
    about_block(B).

answer(["кто", "может", "убить", Mob]) :- !,
    atom_string(M, Mob),
    about_mob(M).

answer(["какая", "кирка", "у", Hero]) :- !,
    atom_string(H, Hero),
    about_hero(H).

answer(["какие", "блоки", "добывает", Tool]) :- !,
    atom_string(T, Tool),
    about_tool(T).

answer(["кто", "сильнее", Left, "или", Right]) :- !,
    atom_string(L, Left),
    atom_string(R, Right),
    about_compare(L, R).

% Три исхода для блока.
% 1. Такого блока нет.
% 2. can_harvest_by_hand/1 — земля, дерево, песок, кирка не нужна.
% 3. Иначе requires_level/2 даёт нужный уровень, can_mine/5 — героев,
%    у которых своя кирка этот уровень перекрывает.
% Если героя нет, can_harvest/2 ищет любую подходящую кирку.
% Пара Level-Tool сортируется по уровню, первый элемент — самая слабая.
about_block(Block) :-
    (   \+ block(Block)
    ->  format('Блока ~w нет в базе.~n', [Block])
    ;   can_harvest_by_hand(Block)
    ->  format('~w добывается рукой, кирка не нужна.~n', [Block])
    ;   requires_level(Block, Need),
        findall(Hero-Tool-Have-Need, can_mine(Hero, Tool, Block, Have, Need), Miners),
        (   Miners \= []
        ->  format('Для ~w подойдёт: ', [Block]),
            write_miners(Miners),
            writeln('.')
        ;   findall(Level-Tool, (can_harvest(Tool, Block), tool_level(Tool, Level)), Tools),
            (   Tools = []
            ->  format('В базе нет кирки, которой можно добыть ~w.~n', [Block])
            ;   sort(Tools, [Level-Tool|_]),
                format('Ни один герой не держит кирку для ~w. Достаточно ~w, уровень ~w (блоку нужно ~w).~n',
                       [Block, Tool, Level, Need])
            )
        )
    ).

% Печать списка героев. Первое правило — последний элемент, без запятой.
% Вторая берёт голову списка и зовёт себя для хвоста.
write_miners([Hero-Tool-Have-Need]) :- !,
    format('~w с ~w (уровень ~w, блоку нужно ~w)', [Hero, Tool, Have, Need]).
write_miners([Hero-Tool-Have-Need|Rest]) :-
    format('~w с ~w (уровень ~w, блоку нужно ~w), ', [Hero, Tool, Have, Need]),
    write_miners(Rest).

% Мирного моба can_kill/5 не убивает: в правиле стоит hostile/1.
% drops/2 может не быть, тогда пишем «ничего». none из can_kill тоже показываем так.
% findall/3 собирает всех героев, для которых can_kill заканчивается win.
about_mob(Mob) :-
    (   \+ mob(Mob)
    ->  format('Моба ~w нет в базе.~n', [Mob])
    ;   (drops(Mob, Loot) -> true ; Loot = 'ничего'),
        (   passive(Mob)
        ->  format('~w мирный, убивать его не нужно. Дроп, если добыть: ~w.~n', [Mob, Loot])
        ;   findall(Hero, can_kill(Hero, _, Mob, _, win), Heroes),
            (   Heroes = []
            ->  format('Ни один герой не может убить ~w.~n', [Mob])
            ;   (Loot = none -> Shown = 'ничего' ; Shown = Loot),
                atomic_list_concat(Heroes, ', ', List),
                format('~w можно убить. Подойдут: ~w. Дроп: ~w.~n', [Mob, List, Shown])
            )
        )
    ).

% Уровень кирки, кто её держит и какие блоки она берёт по can_harvest/2.
about_tool(Tool) :-
    (   \+ tool(Tool)
    ->  format('Кирки ~w нет в базе.~n', [Tool])
    ;   tool_level(Tool, Level),
        findall(Hero, wields(Hero, Tool), Holders),
        findall(Block, can_harvest(Tool, Block), Blocks),
        join_names(Holders, 'никто', Held),
        join_names(Blocks, 'ни одного блока', Mined),
        format('~w: уровень ~w. Держит: ~w. Хватает уровня для: ~w.~n',
               [Tool, Level, Held, Mined])
    ).

% Кирка героя, блоки, которые он добывает своей киркой, и сравнение силы.
% stronger_hero(Hero, Other) — герой сильнее Other.
% stronger_hero(Other, Hero) — кто-то сильнее этого героя.
about_hero(Hero) :-
    (   \+ hero(Hero)
    ->  format('Героя ~w нет в базе.~n', [Hero])
    ;   (   wields(Hero, Tool),
            tool_level(Tool, Level)
        ->  format('~w держит ~w (уровень ~w). ', [Hero, Tool, Level])
        ;   format('~w ничего не держит. ', [Hero])
        ),
        findall(Block, can_mine(Hero, _, Block, _, _), Blocks),
        join_names(Blocks, 'ничего из блоков с требуемым уровнем', Mined),
        format('Может добыть: ~w.', [Mined]),
        findall(Other, stronger_hero(Hero, Other), Stronger),
        findall(Other, stronger_hero(Other, Hero), Weaker),
        (   Stronger \= []
        ->  atomic_list_concat(Stronger, ', ', S),
            format(' Сильнее, чем ~w.', [S])
        ;   true
        ),
        (   Weaker \= []
        ->  atomic_list_concat(Weaker, ', ', W),
            format(' Слабее, чем ~w.', [W])
        ;   true
        ),
        nl
    ).

% Сначала отсеиваем имена, которых нет среди hero/1.
% Иначе stronger_hero/2 в одну сторону, в другую или равенство уровней.
about_compare(Left, Right) :-
    findall(Name, (member(Name, [Left, Right]), \+ hero(Name)), Missing),
    (   Missing \= []
    ->  atomic_list_concat(Missing, ', ', List),
        format('В базе нет героя: ~w.~n', [List])
    ;   stronger_hero(Left, Right)
    ->  format('~w сильнее, чем ~w: у него кирка более высокого уровня.~n', [Left, Right])
    ;   stronger_hero(Right, Left)
    ->  format('~w сильнее, чем ~w: у него кирка более высокого уровня.~n', [Right, Left])
    ;   format('~w и ~w равны по силе кирки.~n', [Left, Right])
    ).

% Пустой список заменяется готовой фразой («никто», «ни одного блока»).
% Непустой склеивается через запятую.
join_names([], Empty, Empty).
join_names([H|T], _, Text) :-
    atomic_list_concat([H|T], ', ', Text).
