class Solution:
    def minLights(self, lights: list[int]) -> int:
        # Time: O(n), Space: O(n)
        n = len(lights)
        diff = [0] * (n + 1)

        for i, v in enumerate(lights):
            if v > 0:
                l = max(0, i - v)
                r = min(n - 1, i + v)
                diff[l] += 1
                diff[r + 1] -= 1

        active = 0
        covered_until = -1
        ans = 0

        for i in range(n):
            active += diff[i]
            if active == 0 and i > covered_until:
                ans += 1
                # Place an additional bulb at min(n - 1, i + 1) to cover [i, i + 2]
                covered_until = i + 2

        return ans
