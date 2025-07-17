## Nominal Ingest App Frontend

This is the frontend for the Nominal Ingest App, built with React and TypeScript using Vite.

### Prerequisites
- Node.js (v18 or newer recommended)
- npm (comes with Node.js)

### Setup
1. Install dependencies:
   ```sh
   npm install
   ```

2. Start the development server:
   ```sh
   npm run dev
   ```
   The app will be available at `http://localhost:5173` by default.

### Build for Production
To build the app for production:
```sh
npm run build
```
The output will be in the `dist/` directory.

### Linting
To check code style and lint errors:
```sh
npm run lint
```

### Project Structure
- `src/` - Main source code
- `api/` - API calls
- `components/` - React components
- `dialogs/` - Dialog components
- `hooks/` - Custom React hooks
- `utils/` - Utility functions

### Environment Variables
You can configure API endpoints and other settings in a `.env` file at the project root.