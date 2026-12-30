from collections import Counter


class Solution:
    def kthDistinct(self, arr: list[str], k: int) -> str:
        # Time: O(n), Space: O(n) (treating bounded string length <= 5 as O(1))
        counts = Counter(arr)
        for s in arr:
            if counts[s] == 1:
                k -= 1
                if k == 0:
                    return s
        return ""
