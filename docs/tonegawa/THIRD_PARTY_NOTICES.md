# Sources and notices

tonegawa is derived from mikeryan 1.3.6 by sugishun-tech.
The MIT license is preserved in LICENSE.

The content parser, X / YouTube / image embedding rules, timestamp pagination,
NIP-19 codec and public-data BIP-340 verifier are adapted from that project.
No npm dependency, remote JavaScript library, or CDN script is required.
Third-party media runs only in the provider's sandboxed iframe or an image.

`tests/fixtures/bip340.json` contains public BIP-340 verification vectors.
It omits secret-key and auxiliary-randomness columns. The vectors are used
under CC0 1.0, one of the licenses offered by the BIP-340 specification.

- BIP-340: https://github.com/bitcoin/bips/blob/master/bip-0340.mediawiki
- Vectors: https://github.com/bitcoin/bips/blob/master/bip-0340/test-vectors.csv
- CC0: https://creativecommons.org/publicdomain/zero/1.0/
- NIP-01: https://github.com/nostr-protocol/nips/blob/master/01.md
- NIP-19: https://github.com/nostr-protocol/nips/blob/master/19.md
- GitHub Pages: https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages
- JavaScript SEO: https://developers.google.com/search/docs/crawling-indexing/javascript/javascript-seo-basics

The verifier only checks public data. The app has no signing, account, or
secret-key handling. Public test fixtures must not be used as real accounts.
