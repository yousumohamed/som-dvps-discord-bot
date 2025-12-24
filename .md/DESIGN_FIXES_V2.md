# Design Fixes & Documentation Update

## Changes Implemented

### 1. Color System Update
- Switched documentation accent color from **Green** to **Yellow** (`yellow-btn`) to match the Som DVPS brand.
- Updated all buttons, links, borders, and sidebar highlights.

### 2. Header & Navigation Refinement
- **Clickable Logo**: The "Som DVPS" logo and name now link individually to the homepage (`/`) across all templates (`index.html`, `base.html`, `docs_base.html`).
- **Search Bar Removal**: Removed the non-functional search bar from both the homepage and documentation headers for a cleaner look.
- **Theme Toggle**: Verified presence and functionality in the dashboard header (`base.html`).

### 3. Documentation Improvements
- **Welcome Page Created**: Fixed the 404 error by creating the `docs_welcome.html` page with detailed info about the Welcome feature.
- **Welcome Menu Icon**: Removed the icon from "Welcome Messages" in the sidebar as requested.
- **Content Updated**: All documentation pages (`introduction`, `setup`, `moderation`, `welcome`) now use the yellow styling.

## Files Modified/Created
- `dashboard/templates/docs_base.html`
- `dashboard/templates/docs_introduction.html`
- `dashboard/templates/docs_setup.html`
- `dashboard/templates/docs_moderation.html`
- `dashboard/templates/docs_welcome.html` (New)
- `dashboard/templates/index.html`
- `dashboard/templates/base.html`
- `dashboard/main.py` (Added `/docs/welcome` route)

## Deployment
```bash
git add .
git commit -m "Apply yellow branding, fix docs 404, clean up header"
git push
```
