---
title: Mobile App
tags: [mobile, ios, android, release]
---

# Mobile App Playbook

Scaffold a cross-platform mobile app that's ready for the app stores: sensible
navigation, offline-first data, push notifications, and a release checklist.

## Stack

Default to a cross-platform framework (React Native / Flutter) unless the
product genuinely needs native modules. One codebase, two stores, shared logic.

## Build order

1. **Navigation first.** Define the screen graph (tabs + stacks) before screens.
2. **State & data layer.** A single source of truth for app state; a repository
   layer that talks to the API and the local cache.
3. **Offline-first.** Read from local storage, sync in the background, resolve
   conflicts deterministically. The app must work on a flaky connection.
4. **Auth.** Secure token storage (Keychain / Keystore), refresh flow, logout
   that wipes local data.
5. **Push notifications.** Request permission at the right moment, handle
   foreground + background + cold-start cases.
6. **Polish.** Loading, empty, and error states for every screen. Deep links.

## Non-negotiables

- **Never block the UI thread.** Network and disk work off the main thread.
- **No secrets in the bundle.** API keys that must be secret live server-side.
- **Handle the three states.** Loading, empty, error — always.
- **Accessibility.** Dynamic type, screen-reader labels, ≥44px touch targets.

## Release checklist

- [ ] Version + build number bumped
- [ ] App icons + splash screens for all sizes
- [ ] Store listing: description, screenshots, keywords
- [ ] Privacy manifest / data-collection disclosure completed
- [ ] Crash reporting + analytics wired
- [ ] Tested on a real device (not just simulator) on the oldest supported OS
- [ ] Deep links + push verified on a release build
- [ ] Rollback / phased-release plan set
- [ ] Signing keys backed up out-of-band

## Definition of done

- [ ] Core flow works offline then syncs
- [ ] Auth survives app restart; logout wipes data
- [ ] Push works in all three app states
- [ ] Release build installs and runs on a physical device
- [ ] Store metadata complete

## Templates

- `templates/app-structure.md` — the folder layout and responsibilities.
