class Solution:
    def maxProfit(self, n: int, edges: List[List[int]], score: List[int]) -> int:
        # Time: O(n^3 + S * d) where S is the number of pruned reachable DAG ideals
        #       (at most 3^(n/2) for disjoint edges, usually much smaller with peeling,
        #       dominance edges, and sink/forced-min pruning) and d is avg out-degree.
        # Space: O(max layer size of S).
        if not edges:
            score_sorted = sorted(score)
            return sum((i + 1) * s for i, s in enumerate(score_sorted))

        # Build transitive closure using bitmasks
        anc = [0] * n
        desc = [0] * n
        for u, v in edges:
            anc[v] |= 1 << u
            desc[u] |= 1 << v

        for k in range(n):
            ak = anc[k]
            dk = desc[k]
            d = dk
            while d:
                b = d & -d
                d ^= b
                anc[b.bit_length() - 1] |= ak
            a = ak
            while a:
                b = a & -a
                a ^= b
                desc[b.bit_length() - 1] |= dk

        left_pos = 1
        right_pos = n
        base_profit = 0
        alive = (1 << n) - 1
        order = sorted(range(n), key=lambda i: (score[i], i))

        # Iteratively peel forced min-score sources / max-score sinks
        # and add dominance virtual edges u -> v when score[u] <= score[v],
        # anc[u] <= anc[v], and desc[v] <= desc[u].
        changed = True
        while changed and alive:
            changed = False

            # Peel minimum-score alive node if it is a source
            min_node = -1
            for u in order:
                if (alive >> u) & 1:
                    min_node = u
                    break
            if min_node != -1 and (anc[min_node] & alive) == 0:
                base_profit += left_pos * score[min_node]
                left_pos += 1
                alive ^= 1 << min_node
                changed = True
                continue

            # Peel maximum-score alive node if it is a sink
            max_node = -1
            for u in reversed(order):
                if (alive >> u) & 1:
                    max_node = u
                    break
            if max_node != -1 and (desc[max_node] & alive) == 0:
                base_profit += right_pos * score[max_node]
                right_pos -= 1
                alive ^= 1 << max_node
                changed = True
                continue

            # Add dominance virtual edges between alive nodes
            alive_order = [u for u in order if (alive >> u) & 1]
            m_cur = len(alive_order)
            for i in range(m_cur):
                u = alive_order[i]
                au = anc[u] & alive
                du = desc[u] & alive
                for j in range(i + 1, m_cur):
                    v = alive_order[j]
                    if (anc[v] >> u) & 1:
                        continue
                    av = anc[v] & alive
                    dv = desc[v] & alive
                    if (au & av) == au and (dv & du) == dv:
                        add_anc = au | (1 << u)
                        add_desc = dv | (1 << v)
                        w = add_desc
                        while w:
                            b = w & -w
                            w ^= b
                            anc[b.bit_length() - 1] |= add_anc
                        w = add_anc
                        while w:
                            b = w & -w
                            w ^= b
                            desc[b.bit_length() - 1] |= add_desc
                        du = desc[u] & alive
                        changed = True

        if not alive:
            return base_profit

        # Remap remaining alive nodes sorted by score ascending
        rem = [u for u in order if (alive >> u) & 1]
        m = len(rem)
        s = [score[u] for u in rem]
        pos_map = {u: i for i, u in enumerate(rem)}

        new_anc = [0] * m
        new_desc = [0] * m
        for i, u in enumerate(rem):
            am = anc[u] & alive
            na = 0
            while am:
                b = am & -am
                am ^= b
                na |= 1 << pos_map[b.bit_length() - 1]
            new_anc[i] = na

            dm = desc[u] & alive
            nd = 0
            while dm:
                b = dm & -dm
                dm ^= b
                nd |= 1 << pos_map[b.bit_length() - 1]
            new_desc[i] = nd

        anc = new_anc
        desc = new_desc

        # Build transitive reduction adjacency list for fast ready-mask updates
        adj = [[] for _ in range(m)]
        non_sinks = 0
        init_ready = 0
        for u in range(m):
            if anc[u] == 0:
                init_ready |= 1 << u
            du = desc[u]
            if du:
                non_sinks |= 1 << u
                d = du
                while d:
                    b = d & -d
                    d ^= b
                    v = b.bit_length() - 1
                    if (du & anc[v]) == 0:
                        adj[u].append(v)

        # Layer-by-layer bitmask DP with pruning:
        # 1. Forced min: if the lowest-score remaining node is ready, take only it.
        # 2. Sink pruning: never take a ready sink unless it is the lowest-score ready node.
        dp = {0: base_profit}
        ready_map = {0: init_ready}

        for step in range(m):
            pos = left_pos + step
            nxt = {}
            nxt_ready = {}
            for mask, profit in dp.items():
                ready = ready_map[mask]
                lsb_zero = (~mask) & (mask + 1)
                if ready & lsb_zero:
                    cand = lsb_zero
                else:
                    min_ready = ready & -ready
                    cand = (ready & non_sinks) | min_ready

                r = cand
                while r:
                    bit = r & -r
                    r ^= bit
                    u = bit.bit_length() - 1
                    new_mask = mask | bit
                    new_profit = profit + pos * s[u]
                    if new_mask in nxt:
                        if new_profit > nxt[new_mask]:
                            nxt[new_mask] = new_profit
                    else:
                        nxt[new_mask] = new_profit
                        nr = ready ^ bit
                        for v in adj[u]:
                            if (new_mask & anc[v]) == anc[v]:
                                nr |= 1 << v
                        nxt_ready[new_mask] = nr
            dp = nxt
            ready_map = nxt_ready

        return dp[(1 << m) - 1]
