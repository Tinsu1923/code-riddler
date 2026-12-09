# Code Riddler frontend prototype

Requires Node.js 20.19+ or 22.12+. Run `npm install` then `npm run dev` from this folder. Open the local URL printed by Vite. `npm run build` creates a production bundle.

This is a local demo, not a secure or connected application. Use sample credentials only. Login is simulated; social login is not implemented. Data, points and display name are stored in browser localStorage. Answers are matched against comma-separated accepted strings, not semantic evaluation. Code snippets are displayed, never executed. Revealing answers forfeits points for the current attempt. Sample statistics and badges are illustrative. No real account ownership or permissions are enforced. The wireframe's pagination, sorting, notifications, password reset, registration and detailed attempt analytics are not implemented.

Backend integration: replace local data reads and writes in main.jsx with calls to the team's actual API after agreeing on authentication, challenge CRUD, riddle submission, points and rankings. Server must validate ownership and scoring and not expose accepted answers to solvers. Do not commit credentials. The prototype uses React and Vite with CSS, without router or icon dependencies; navigation is in-memory.

AI contribution: generated React/CSS implementation based on user-supplied wireframes and storyboards. User should review, test and document their actual modifications and testing in the required HCC.
