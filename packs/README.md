# Lockpick GTO library packs: heads-up, 15 to 25 bb

Six downloads. Each holds four spots (raised pot, limped pot, 3-bet pot, limp-raised pot) at one stack depth,
with 50 solved flops for each spot: 1,200 flops in all, every one solved to within 0.3% of the pot.

| Download | Size |
|---|---|
| [15 bb, with the ante](https://github.com/nyarkocaster/lockpick-gto/raw/library-1210/packs/lockpick-library-hu-15bb-ante.zip) | 10.7 MB |
| [15 bb, no ante](https://github.com/nyarkocaster/lockpick-gto/raw/library-1210/packs/lockpick-library-hu-15bb-no-ante.zip) | 11.0 MB |
| [20 bb, with the ante](https://github.com/nyarkocaster/lockpick-gto/raw/library-1210/packs/lockpick-library-hu-20bb-ante.zip) | 12.3 MB |
| [20 bb, no ante](https://github.com/nyarkocaster/lockpick-gto/raw/library-1210/packs/lockpick-library-hu-20bb-no-ante.zip) | 12.6 MB |
| [25 bb, with the ante](https://github.com/nyarkocaster/lockpick-gto/raw/library-1210/packs/lockpick-library-hu-25bb-ante.zip) | 13.7 MB |
| [25 bb, no ante](https://github.com/nyarkocaster/lockpick-gto/raw/library-1210/packs/lockpick-library-hu-25bb-no-ante.zip) | 14.1 MB |

## How to use one

1. Download a zip and unzip it anywhere.
2. In Lockpick GTO, open **Library**, then **Packs**, then **Add a pack folder**.
3. Pick the unzipped folder (or one spot folder inside it, such as `hu20a_raise`).
4. The flops are listed as cards. Click one and it opens at once. Turns and rivers are solved when you pick the card,
   usually in a second or two.

Spot folders are named `hu<stack><a|n>_<line>`: `a` with the ante, `n` without; the lines are `raise`
(raise and call), `limp` (limp and check), `3bet` (raise, 3-bet, call) and `limpraise` (limp, raise, call).
The ranges and bet sizes come from Lockpick's own solved heads-up preflop charts.

## Checksums (SHA-256)

```
041c65562aa8af4bc04767cb88f0c8091166e4976d6452452da1a3aefe18252f  lockpick-library-hu-15bb-ante.zip
c1ee97fe34ede9f80e372d49edb66213192f60e4b522bfa616729fd3eb678375  lockpick-library-hu-15bb-no-ante.zip
3f73b9ec610046d38bad979ecf6c9579f4614213c37071c7a6c0bbe4554f5f03  lockpick-library-hu-20bb-ante.zip
b212e623df2ac56bb65856e826da7f0402b93bc50874d472d8394629e7062fa2  lockpick-library-hu-20bb-no-ante.zip
f31fccb50ebaf226ff3f943e015a765ab68a2ee3170fe9c8398e047759d28414  lockpick-library-hu-25bb-ante.zip
553f25dfdca2988d9beae7c5ee85cc20c46a720a475edba65659e84704ca82e8  lockpick-library-hu-25bb-no-ante.zip
```
