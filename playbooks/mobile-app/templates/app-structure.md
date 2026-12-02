# Mobile app structure

```
src/
  app/                 # entry, providers, navigation graph
  screens/             # one folder per screen; export a default component
    Home/
      index.tsx
      styles.ts
  components/          # shared presentational components
  navigation/          # tabs + stacks, typed routes
  state/               # app state stores (single source of truth)
  data/
    api/               # HTTP client + endpoint functions
    cache/             # local persistence (SQLite / MMKV / AsyncStorage)
    repositories/      # combine api + cache; UI talks only to these
  lib/                 # utils, formatting, hooks
  assets/              # images, fonts, icons
```

## Rules

- Screens are thin: they render, they dispatch, they navigate. Logic lives in
  `data/repositories`.
- Every screen handles loading / empty / error.
- No direct network calls from components — go through a repository.
- Secrets never ship in the bundle.
