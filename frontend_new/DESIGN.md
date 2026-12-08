# ResumeAi design and implementation

ResumeAi is a standalone RolePilot front end. The visual direction uses a sage-to-charcoal hero, lime accents, subdued glass analytics, a three-dimensional alpine diorama, and a black job discovery area. The layout uses a full-width navigation row and a three-column desktop hero. Mobile prioritizes navigation, headline, island, and jobs, with analytics reflowed below the hero.

## Interaction

- Search by title and location, defaulting to Pakistan. Upload or replace a resume to generate a ranked search.
- Show a labeled design preview on first visit. Live results use publisher-provided posting and application links. Analytics are illustrative.
- Filter results, swipe the carousel, open details, save and dismiss listings. Respect reduced motion.

## Build order

1. Create the stand-alone app and connect its local proxy to the existing FastAPI routes.
2. Implement the dashboard, reusable analytics, listing carousel and real API states.
3. Add the model, motion and graceful WebGL fallback.
4. Verify the build, responsive layout and search flow.
