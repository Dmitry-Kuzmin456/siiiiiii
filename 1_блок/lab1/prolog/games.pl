% =============================================================================
% Lab 1 part 1. Minecraft KB: blocks, mobs, Steve & Alex with pickaxes.                             % Лабораторная 1, часть 1. База знаний Minecraft: блоки, мобы, Стив и Алекс с кирками.
%
% Run:                                                                                              % Запуск:
%   cd lab1/prolog                                                                                  % перейти в каталог lab1/prolog
%   swipl -s games.pl                                                                               % загрузить файл games.pl в SWI-Prolog
% Type a query after ?-  End with a dot.                                                            % Введите запрос после ?-  Закончите точкой.
% ; next answer, Enter stop. Exit: halt.                                                            % ; следующий ответ, Enter остановить. Выход: halt.
%
% Sample queries                                                                                    % Примеры запросов
% 1. Facts:                                                                                         % 1. Факты:
%      hero(steve).                                                                                 % герой(стив).
%      hostile(zombie).                                                                             % враждебный(зомби).
%      tool(X).                                                                                     % инструмент(Икс).
%      hero(X).                                                                                     % герой(Икс).
% 2. And / or / not:                                                                                % 2. И / или / не:
%      hero(X), wields(X, diamond_pickaxe).                                                         % герой(Икс), держит(Икс, алмазная_кирка).
%      block(X); tool(X).                                                                           % блок(Икс); инструмент(Икс).
%      mob(X), \+ hostile(X).                                                                       % моб(Икс), не враждебный(Икс).
% 3. Variables:                                                                                     % 3. Переменные:
%      wields(Hero, Tool).                                                                          % держит(Герой, Инструмент).
%      tool_level(Tool, Level).                                                                     % уровень_инструмента(Инструмент, Уровень).
%      requires_level(obsidian, L).                                                                 % требует_уровень(обсидиан, Эль).
% 4. Rules:                                                                                         % 4. Правила:
%      can_mine(steve, Tool, obsidian, Have, Need).                                                 % может_добыть(стив, Инструмент, обсидиан, Имеется, Нужно).
%      can_mine(alex, Tool, obsidian, Have, Need).                                                  % может_добыть(алекс, Инструмент, обсидиан, Имеется, Нужно).
%      can_kill(steve, Tool, zombie, Drop, Result).                                                 % может_убить(стив, Инструмент, зомби, Дроп, Результат).
%      can_kill(alex, Tool, cow, Drop, Result).                                                     % может_убить(алекс, Инструмент, корова, Дроп, Результат).
%      stronger_hero(H1, H2).                                                                       % сильнее_герой(Г1, Г2).
% 5. Harder:                                                                                        % 5. Сложнее:
%      can_mine(steve, Ts, Block, Hs, Ns), \+ can_mine(alex, _, Block, _, _).                       % может_добыть(стив, Кирки_С, Блок, Имеется_С, Нужно_С), не может_добыть(алекс, _, Блок, _, _).
%      can_kill(Hero, Tool, zombie, Drop, win), can_mine(Hero, _, obsidian, _, _).                  % может_убить(Герой, Инструмент, зомби, Дроп, победа), может_добыть(Герой, _, обсидиан, _, _).
%      hero(H), \+ can_mine(H, _, obsidian, _, _).                                                  % герой(Г), не может_добыть(Г, _, обсидиан, _, _).
%      can_mine(Hero, Tool, Block, Have, Need), Have =:= Need.                                      % может_добыть(Герой, Инструмент, Блок, Имеется, Нужно), Имеется =:= Нужно.
% =============================================================================

% -----------------------------------------------------------------------------
% Unary facts (20+).                                                                                % Одноместные факты (20+).
% -----------------------------------------------------------------------------

hero(steve).                                                                                        % герой(стив).
hero(alex).                                                                                      % герой(алекс).

block(dirt).                                                                                        % блок(земля).
block(stone).                                                                                       % блок(камень).
block(wood).                                                                                        % блок(дерево).
block(sand).                                                                                        % блок(песок).
block(coal_ore).                                                                                    % блок(угольная_руда).
block(iron_ore).                                                                                    % блок(железная_руда).
block(diamond_ore).                                                                                 % блок(алмазная_руда).
block(obsidian).                                                                                    % блок(обсидиан).

mob(zombie).                                                                                        % моб(зомби).
mob(skeleton).                                                                                      % моб(скелет).
mob(creeper).                                                                                       % моб(крипер).
mob(spider).                                                                                        % моб(паук).
mob(enderman).                                                                                      % моб(эндермен).
mob(cow).                                                                                           % моб(корова).
mob(pig).                                                                                           % моб(свинья).
mob(sheep).                                                                                         % моб(овца).

tool(wooden_pickaxe).                                                                               % инструмент(деревянная_кирка).
tool(stone_pickaxe).                                                                                % инструмент(каменная_кирка).
tool(iron_pickaxe).                                                                                 % инструмент(железная_кирка).
tool(diamond_pickaxe).                                                                              % инструмент(алмазная_кирка).

hostile(zombie).                                                                                    % враждебный(зомби).
hostile(skeleton).                                                                                  % враждебный(скелет).
hostile(creeper).                                                                                   % враждебный(крипер).
hostile(spider).                                                                                    % враждебный(паук).
hostile(enderman).                                                                                  % враждебный(эндермен).

passive(cow).                                                                                       % мирный(корова).
passive(pig).                                                                                       % мирный(свинья).
passive(sheep).                                                                                     % мирный(овца).

% -----------------------------------------------------------------------------
% Binary facts (14).                                                                                % Двуместные факты (14).
% wields/2         hero holds a pickaxe                                                             % держит/2 — герой держит кирку
% drops/2          loot                                                                             % дропает/2 — добыча
% requires_level/2 pickaxe level needed for a block                                                 % требует_уровень/2 — уровень кирки, нужный блоку
% tool_level/2     pickaxe power                                                                    % уровень_инструмента/2 — сила кирки
% -----------------------------------------------------------------------------

wields(steve, diamond_pickaxe).                                                                     % держит(стив, алмазная_кирка).
wields(alex, wooden_pickaxe).                                                                       % держит(алекс, деревянная_кирка).

drops(zombie, rotten_flesh).                                                                        % дропает(зомби, гнилая_плоть).
drops(cow, beef).                                                                                   % дропает(корова, говядина).
drops(coal_ore, coal).                                                                              % дропает(угольная_руда, уголь).

requires_level(coal_ore, 1).                                                                        % требует_уровень(угольная_руда, 1).
requires_level(stone, 1).                                                                           % требует_уровень(камень, 1).
requires_level(iron_ore, 2).                                                                        % требует_уровень(железная_руда, 2).
requires_level(diamond_ore, 3).                                                                     % требует_уровень(алмазная_руда, 3).
requires_level(obsidian, 4).                                                                        % требует_уровень(обсидиан, 4).

tool_level(wooden_pickaxe, 1).                                                                      % уровень_инструмента(деревянная_кирка, 1).
tool_level(stone_pickaxe, 2).                                                                       % уровень_инструмента(каменная_кирка, 2).
tool_level(iron_pickaxe, 3).                                                                        % уровень_инструмента(железная_кирка, 3).
tool_level(diamond_pickaxe, 4).                                                                     % уровень_инструмента(алмазная_кирка, 4).

% -----------------------------------------------------------------------------
% Rules (7).                                                                                        % Правила (7).
% -----------------------------------------------------------------------------

% 1. A pickaxe mines a block if its level is high enough.                                           % 1. Кирка добывает блок, если её уровень достаточен.
can_harvest(Tool, Block) :-                                                                         % может_добыть(Инструмент, Блок) :-
    tool_level(Tool, Have),                                                                         % уровень_инструмента(Инструмент, Имеется),
    requires_level(Block, Need),                                                                    % требует_уровень(Блок, Нужно),
    Have >= Need.                                                                                   % Имеется >= Нужно.

% 2. Soft blocks have no requires_level (dirt, wood, sand).                                         % 2. Мягкие блоки без требуемого уровня (земля, дерево, песок).
can_harvest_by_hand(Block) :-                                                                       % можно_добыть_рукой(Блок) :-
    block(Block),                                                                                   % блок(Блок),
    \+ requires_level(Block, _).                                                                    % не требует_уровень(Блок, _).

% 3. Hero, pickaxe, block, pickaxe level, required level (5 args).                                  % 3. Герой, кирка, блок, уровень кирки, требуемый уровень (5 аргументов).
can_mine(Hero, Tool, Block, Have, Need) :-                                                          % может_копать(Герой, Инструмент, Блок, Имеется, Нужно) :-
    wields(Hero, Tool),                                                                             % держит(Герой, Инструмент),
    tool_level(Tool, Have),                                                                         % уровень_инструмента(Инструмент, Имеется),
    requires_level(Block, Need),                                                                    % требует_уровень(Блок, Нужно),
    Have >= Need.                                                                                   % Имеется >= Нужно.

% 4. Hero, pickaxe, mob, loot, result (5 args). No loot -> none.                                    % 4. Герой, кирка, моб, добыча, результат (5 аргументов). Нет добычи -> none.
can_kill(Hero, Tool, Mob, Drop, win) :-                                                             % может_убить(Герой, Инструмент, Моб, Дроп, победа) :-
    wields(Hero, Tool),                                                                             % держит(Герой, Инструмент),
    tool(Tool),                                                                                     % инструмент(Инструмент),
    hostile(Mob),                                                                                   % враждебный(Моб),
    (drops(Mob, Drop) -> true ; Drop = none).                                                       % (дропает(Моб, Дроп) -> истина ; Дроп = нет).

% 5. Armed = holding some pickaxe.                                                                  % 5. Вооружён = держит какую-либо кирку.
armed(Hero) :-                                                                                      % вооружён(Герой) :-
    hero(Hero),                                                                                     % герой(Герой),
    wields(Hero, _).                                                                                % держит(Герой, _).

% 6. Stronger pickaxe.                                                                              % 6. Более сильная кирка.
better_tool(T1, T2) :-                                                                              % лучше_инструмент(И1, И2) :-
    tool_level(T1, A),                                                                              % уровень_инструмента(И1, А),
    tool_level(T2, B),                                                                              % уровень_инструмента(И2, Б),
    A > B.                                                                                          % А > Б.

% 7. Stronger hero = better pickaxe.                                                                % 7. Более сильный герой = лучшая кирка.
stronger_hero(H1, H2) :-                                                                            % сильнее_герой(Г1, Г2) :-
    wields(H1, T1),                                                                                 % держит(Г1, И1),
    wields(H2, T2),                                                                                 % держит(Г2, И2),
    better_tool(T1, T2).                                                                            % лучше_инструмент(И1, И2).