#!/usr/bin/env python3
"""
Trova il/i percorso/i più breve/i tra due parole.
Ogni passo cambia una sola lettera; opzionalmente puo' anche aggiungere
(o togliere) una lettera (--allow-insert).

Uso:
    python words_path.py all.txt cane gatto
    python words_path.py all.txt cane gatti --allow-insert
"""

import argparse
import sys
from collections import defaultdict, deque


def load_words(path):
    with open(path, encoding="utf-8") as f:
        return {line.strip() for line in f if line.strip()}


def build_indexes(words, allow_insert):
    """
    sub_index[pattern]  -> set di parole della stessa lunghezza che corrispondono
                           al pattern con un '*' al posto di una lettera.
    by_len[L]           -> set di parole di lunghezza L (per insert/delete).
    """
    sub_index = defaultdict(set)
    by_len = defaultdict(set)
    for w in words:
        by_len[len(w)].add(w)
        for i in range(len(w)):
            sub_index[w[:i] + "*" + w[i + 1:]].add(w)
    return sub_index, by_len


def make_neighbors_fn(words, sub_index, by_len, allow_insert):
    """Restituisce una funzione neighbors(word) con cache (memoization)."""
    cache = {}

    def neighbors(word):
        cached = cache.get(word)
        if cached is not None:
            return cached

        res = set()
        # Sostituzioni
        for i in range(len(word)):
            res.update(sub_index.get(word[:i] + "*" + word[i + 1:], ()))
        res.discard(word)

        if allow_insert:
            # Inserimento: pattern con '*' aggiunto in ogni posizione,
            # cercato nell'indice (che contiene anche le parole piu' lunghe).
            if by_len.get(len(word) + 1):
                for i in range(len(word) + 1):
                    res.update(sub_index.get(word[:i] + "*" + word[i:], ()))
            # Cancellazione: tolgo una lettera e verifico se esiste.
            shorter = by_len.get(len(word) - 1)
            if shorter:
                for i in range(len(word)):
                    cand = word[:i] + word[i + 1:]
                    if cand in shorter:
                        res.add(cand)

        cache[word] = res
        return res

    return neighbors


def shortest_paths(start, end, words, allow_insert):
    if start not in words:
        raise SystemExit(f"Parola di partenza non nel dizionario: {start!r}")
    if end not in words:
        raise SystemExit(f"Parola di arrivo non nel dizionario: {end!r}")
    if start == end:
        return [[start]]

    sub_index, by_len = build_indexes(words, allow_insert)
    neighbors = make_neighbors_fn(words, sub_index, by_len, allow_insert)

    # BFS a livelli, tenendo traccia di TUTTI i predecessori per ricostruire
    # tutti i cammini minimi.
    parents = defaultdict(set)
    level = {start: 0}
    frontier = {start}
    found = False
    depth = 0
    while frontier and not found:
        depth += 1
        next_frontier = defaultdict(set)
        for w in frontier:
            for nb in neighbors(w):
                if nb in level and level[nb] < depth:
                    continue  # gia' raggiunto prima
                if nb not in level or level[nb] == depth:
                    next_frontier[nb].add(w)
        if not next_frontier:
            break
        for nb, ps in next_frontier.items():
            if nb not in level:
                level[nb] = depth
            parents[nb].update(ps)
            if nb == end:
                found = True
        frontier = set(next_frontier.keys())

    if end not in parents:
        return []

    # Ricostruisce tutti i cammini con backtracking.
    paths = []

    def backtrack(node, acc):
        if node == start:
            paths.append([start] + acc[::-1])
            return
        for p in parents[node]:
            backtrack(p, acc + [node])

    backtrack(end, [])
    return paths


HL_ON = "\033[1;31m"   # bold rosso
HL_OFF = "\033[0m"


def highlight_change(prev, curr, use_color=True):
    """Restituisce `curr` con evidenziata la lettera cambiata/inserita
    rispetto a `prev`. Per le cancellazioni evidenzia il carattere
    *successivo* alla posizione rimossa (oppure il precedente se in fondo)."""
    on, off = (HL_ON, HL_OFF) if use_color else ("[", "]")

    if len(prev) == len(curr):
        for i, (a, b) in enumerate(zip(prev, curr)):
            if a != b:
                return curr[:i] + on + curr[i] + off + curr[i + 1:]
        return curr  # uguali
    if len(curr) == len(prev) + 1:
        # inserimento: trova prima posizione differente
        i = 0
        while i < len(prev) and prev[i] == curr[i]:
            i += 1
        return curr[:i] + on + curr[i] + off + curr[i + 1:]
    if len(curr) == len(prev) - 1:
        # cancellazione: posizione della lettera rimossa in `prev`
        i = 0
        while i < len(curr) and prev[i] == curr[i]:
            i += 1
        # evidenzio l'intorno in curr (lettera precedente o successiva)
        j = min(i, len(curr) - 1)
        if j < 0:
            return curr
        return curr[:j] + on + curr[j] + off + curr[j + 1:]
    return curr


def format_path(path, use_color=True):
    out = [path[0]]
    for prev, curr in zip(path, path[1:]):
        out.append(highlight_change(prev, curr, use_color))
    return " -> ".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dictionary", help="file con una parola per riga")
    ap.add_argument("start")
    ap.add_argument("end")
    ap.add_argument("--allow-insert", action="store_true",
                    help="consenti anche inserimento/cancellazione di una lettera")
    ap.add_argument("--max-paths", type=int, default=20,
                    help="numero massimo di percorsi da stampare (default 20)")
    ap.add_argument("--no-color", action="store_true",
                    help="usa parentesi quadre invece dei colori ANSI")
    args = ap.parse_args()

    words = load_words(args.dictionary)
    paths = shortest_paths(args.start.strip(), args.end.strip(),
                           words, args.allow_insert)

    if not paths:
        print("Nessun percorso trovato.")
        sys.exit(1)

    print(f"Lunghezza minima: {len(paths[0]) - 1} passi "
          f"({len(paths[0])} parole). Trovati {len(paths)} percorsi.")
    use_color = not args.no_color
    for i, p in enumerate(paths[:args.max_paths], 1):
        print(f"{i:3d}: " + format_path(p, use_color))
    if len(paths) > args.max_paths:
        print(f"... ({len(paths) - args.max_paths} percorsi non mostrati)")


if __name__ == "__main__":
    main()
