# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Lifting Diary Course - a Next.js web application for tracking lifting workouts.

## Development Commands

```bash
npm run dev      # Start development server with hot reload
npm run build    # Build production bundle
npm start        # Start production server
npm run lint     # Run ESLint
```

## Tech Stack

- **Framework**: Next.js 16 with App Router
- **Language**: TypeScript (strict mode)
- **UI**: React 19, Tailwind CSS 4
- **Auth**: Clerk (`@clerk/nextjs`)
- **Fonts**: Geist font family (sans-serif and monospace)

## Architecture

This project uses the Next.js App Router pattern:

- `/app` - Application routes and layouts (file-based routing)
  - `layout.tsx` - Root layout with metadata and font configuration
  - `page.tsx` - Route pages
  - `globals.css` - Global styles with Tailwind and CSS variables
- `/public` - Static assets

### Key Patterns

- **Server Components**: React Server Components are the default
- **Path Aliases**: Use `@/*` to import from the project root
- **Dark Mode**: Implemented via CSS `prefers-color-scheme` media query with `--background` and `--foreground` CSS variables

### Authentication (Clerk)

- `proxy.ts` - Middleware using `clerkMiddleware()` from `@clerk/nextjs/server`
- `<ClerkProvider>` wraps the app in `layout.tsx`
- Use `<SignedIn>`, `<SignedOut>`, `<UserButton>`, `<SignInButton>`, `<SignUpButton>` components from `@clerk/nextjs`
- Server-side auth: `import { auth } from "@clerk/nextjs/server"` (use with `await`)
