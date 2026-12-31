# What to cut and what to keep

The examples come from a React Native app. Read them for the pattern.

These lists are starting points. The question decides: what realistic bug would make only this test fail? When you are
unsure, keep the test: a junk test left behind costs less than a lost regression test.

## Usually junk

- "Renders without crashing", or a snapshot of a large screen or widget
- Checks a style value, a constant, a prop passed through, or something TypeScript already proves
- Mocks a hook, store or service, then asserts the mocked value came back
- Tests that Zustand, FlashList, Reanimated or another library works
- Sets a plain Zustand field and reads it back
- Copies a widget factory's type-to-component map
- Re-tests a design-system component inside a screen that uses it
- Checks that removed code is still gone

**Renders without crashing.** `LoaderBar.test.tsx`:

```tsx
it('still renders normally (no regression from the cleanup fix)', () => {
  // renders <LoaderBar />
  expect(tree.toJSON()).not.toBeNull();
```

DELETE. "Regression" is only in the name. The test above it, `stops the loop animation on unmount`, pins the real crash
and renders the component anyway.

**The name promises more than the test checks.** `UnavailableItemList.test.tsx` has `renders one row per item, gapped by
the card rather than a divider element`. It never looks at a gap or a divider, only that two rows exist, which `renders a
row per item with name, unavailable tag and quantity` already checks. DELETE, covered by that test.

## Usually worth keeping

Keep these unless a stronger test is proven, by breaking the code, to cover them:

- Cart, pricing, offers, checkout, payment, order status, login
- Server-driven UI: unknown widget types, missing or bad fields, action handling
- Request behaviour we wrote: cache keys, dedupe, stale responses, retries, optimistic rollback
- Pure logic with edge cases: URL transforms, media type detection, parsing
- Deep links and push notification routing
- Design-system component behaviour: controlled state, disabled, accessibility
- Persisted-store migrations and Remote Config fallbacks
- Any test for a bug that really happened

## Looks like junk, is not

**A style check that pins a real bug.** `ProductRow.test.tsx` asserts `flex: 1` on every
cell. The comment on top names the bug ticket: when a cell's flex changes while mounted, cards overlap. KEEP. A style check
is junk when it repeats the stylesheet, not when the style is the fix.

**Nothing on screen.** `SchemaRenderer.test.tsx`, `skips unknown widget types
and tracks the skip`: old app versions meet new backend widgets, so this null is the contract. KEEP.

**A hard-coded string.** A cache key or storage key test looks like a constant check. If two inputs could share one key,
users see each other's data or a stale list. KEEP when the key is built from inputs.

## Shortening

**Weak assertion (FIX).** `UnavailableItemList.test.tsx` again: `falls back to a name+index key when an item has no id`
only counts two rows. React renders both rows even when their keys collide, so the test can't fail for the bug it names.
Before and after:

```tsx
expect(tree.root.findAllByType('ProductImage' as never)).toHaveLength(2);
```

```tsx
const errors = jest.spyOn(console, 'error').mockImplementation(() => {});
render({ items: [{ name: 'Same' }, { name: 'Same' }] });
expect(errors).not.toHaveBeenCalled();
errors.mockRestore();
```

**Repeated steps (MERGE or TRIM).** Several tests that differ only in input become one `it.each`, one row per edge case.
One map-style resolver test covers seven bad inputs this way in 21 lines. Merge only when setup, behaviour and expected outcome are the same kind; otherwise a failure no longer says
what broke.
