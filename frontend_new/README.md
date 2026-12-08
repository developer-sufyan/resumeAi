# ResumeAi

Run from `frontend_new` with `npm install` and `npm run dev`. ResumeAi uses port 3001. Run the existing FastAPI backend on port 8000. Set `NOVA_API_ORIGIN` to use a different backend origin.

See [DESIGN.md](DESIGN.md) for the design and interaction plan. The existing frontend has its own port and deployment.

## Live search and resume flow

- Title searches call `POST /api/v1/jobs/search` through the same-origin proxy. The location defaults to Pakistan.
- PDF upload calls `POST /api/v1/agent/run`. Replacing a resume includes the saved resume ID. Find my matches searches the stored resume.
- The browser stores the resume ID, display filename, and saved jobs locally. The PDF goes to the existing backend. The app uses source-provided URLs for live listing and application actions.
- Initial listings and the market analytics are illustrative. The notification panel displays search warnings. The messages panel currently shows an empty state.

## 3D assets

Run `node scripts/build-island.mjs` from this folder to regenerate the original textured GLB. The scene uses merged geometry, independently animated rock fragments, a pixel ratio cap, and a baked texture atlas split across stone and foliage materials. A WebP poster is used during model loading and on devices without WebGL. Reduced motion stops the idle 3D animation.

Run `npm run build` to verify the production build, then `npm start` to serve it on port 3001.

