---
name: Intelligent Resume Architecture
colors:
  surface: '#f9f9fc'
  surface-dim: '#dadadc'
  surface-bright: '#f9f9fc'
  surface-container-lowest: '#ffffff'
  surface-container-low: '#f3f3f6'
  surface-container: '#eeeef0'
  surface-container-high: '#e8e8ea'
  surface-container-highest: '#e2e2e5'
  on-surface: '#1a1c1e'
  on-surface-variant: '#42474f'
  inverse-surface: '#2f3133'
  inverse-on-surface: '#f0f0f3'
  outline: '#727780'
  outline-variant: '#c2c7d1'
  surface-tint: '#2d6197'
  primary: '#00355f'
  on-primary: '#ffffff'
  primary-container: '#0f4c81'
  on-primary-container: '#8ebdf9'
  inverse-primary: '#a0c9ff'
  secondary: '#2d4add'
  on-secondary: '#ffffff'
  secondary-container: '#4b65f7'
  on-secondary-container: '#fffbff'
  tertiary: '#2c343f'
  on-tertiary: '#ffffff'
  tertiary-container: '#434b56'
  on-tertiary-container: '#b3bbc8'
  error: '#ba1a1a'
  on-error: '#ffffff'
  error-container: '#ffdad6'
  on-error-container: '#93000a'
  primary-fixed: '#d2e4ff'
  primary-fixed-dim: '#a0c9ff'
  on-primary-fixed: '#001c37'
  on-primary-fixed-variant: '#07497d'
  secondary-fixed: '#dee0ff'
  secondary-fixed-dim: '#bac3ff'
  on-secondary-fixed: '#000f5c'
  on-secondary-fixed-variant: '#052fc8'
  tertiary-fixed: '#dbe3f1'
  tertiary-fixed-dim: '#bfc7d4'
  on-tertiary-fixed: '#141c26'
  on-tertiary-fixed-variant: '#3f4752'
  background: '#f9f9fc'
  on-background: '#1a1c1e'
  surface-variant: '#e2e2e5'
typography:
  display-lg:
    fontFamily: Manrope
    fontSize: 36px
    fontWeight: '800'
    lineHeight: 44px
    letterSpacing: -0.02em
  headline-md:
    fontFamily: Manrope
    fontSize: 24px
    fontWeight: '700'
    lineHeight: 32px
    letterSpacing: -0.01em
  title-sm:
    fontFamily: Manrope
    fontSize: 18px
    fontWeight: '600'
    lineHeight: 24px
  body-md:
    fontFamily: Manrope
    fontSize: 14px
    fontWeight: '400'
    lineHeight: 20px
  body-sm:
    fontFamily: Manrope
    fontSize: 13px
    fontWeight: '400'
    lineHeight: 18px
  label-caps:
    fontFamily: Manrope
    fontSize: 11px
    fontWeight: '700'
    lineHeight: 16px
    letterSpacing: 0.05em
  data-tabular:
    fontFamily: Manrope
    fontSize: 14px
    fontWeight: '500'
    lineHeight: 20px
rounded:
  sm: 0.125rem
  DEFAULT: 0.25rem
  md: 0.375rem
  lg: 0.5rem
  xl: 0.75rem
  full: 9999px
spacing:
  sidebar_width: 280px
  container_max_width: 1440px
  gutter: 24px
  margin_page: 32px
  unit: 4px
  stack_sm: 8px
  stack_md: 16px
  stack_lg: 24px
---

## Brand & Style

This design system is built for a professional desktop environment where analytical precision and information clarity are paramount. The brand personality is authoritative yet enabling, designed to evoke a sense of structured intelligence and career-defining reliability. 

The aesthetic follows a **Corporate / Modern** style with a focus on high-density information architecture. It leverages generous whitespace to prevent cognitive overload while maintaining the compact layout necessary for complex resume parsing and comparative analysis. The interface avoids unnecessary decorative elements, opting instead for a "utilitarian elegance" that prioritizes the user's data and insights.

## Colors

The palette is anchored by a deep "Professional Blue" (#0F4C81) which serves as the primary signal for trust and stability. This is used for navigation backgrounds, primary actions, and brand-critical headers. 

- **Primary:** #0F4C81 — Used for the core brand identity and primary interaction states.
- **Secondary:** #536DFE — A more vibrant indigo used for data accents, progress indicators, and interactive highlights.
- **Surface Neutrals:** A sophisticated range of cool grays (from #F8F9FA to #1A1C1E) is used to create distinct structural zones, such as sidebars and data grids.
- **Status Colors:** Semantic reds and greens are muted to maintain the professional tone, used exclusively for validation and scoring metrics.

## Typography

This design system utilizes **Manrope** exclusively to maintain a modern, systematic feel. The typography system is optimized for high-contrast readability.

- **Contrast:** Headings use heavy weights (700-800) against light backgrounds to create a clear visual anchor for sections.
- **Density:** Body sizes are slightly reduced (14px/13px) to facilitate high data density without sacrificing legibility, supported by generous line heights.
- **Precision:** Label styles utilize uppercase tracking for secondary metadata, and data-heavy views use tabular lining figures to ensure numbers align perfectly in comparison tables.

## Layout & Spacing

The layout utilizes a **Fixed-Fluid Hybrid** model. A fixed-width sidebar (280px) provides persistent navigation and global filters, while the main content area utilizes a 12-column fluid grid that caps at 1440px to ensure line lengths remain readable on ultra-wide monitors.

The spacing rhythm is based on a 4px baseline grid. Information density is achieved through "Tight Internal, Loose External" spacing—elements within a data card are tightly grouped (8px), while the cards themselves are separated by larger gutters (24px) to provide visual breathing room.

## Elevation & Depth

This design system uses **Tonal Layers** and **Low-contrast Outlines** rather than aggressive shadows. This keeps the interface feeling flat and modern, suitable for a professional data tool.

- **Level 0 (Base):** The canvas color (#F4F7F9), providing a neutral background.
- **Level 1 (Cards/Sidebar):** Pure white (#FFFFFF) surfaces with a subtle 1px border (#E1E4E8). No shadow.
- **Level 2 (Popovers/Modals):** Pure white surfaces with a soft, diffused ambient shadow (0px 4px 20px rgba(15, 76, 129, 0.08)) to indicate temporary interaction.
- **Depth via Color:** Active states in the sidebar are indicated by a subtle secondary color tint rather than physical elevation.

## Shapes

The shape language is **Soft (0.25rem)**. This subtle rounding strikes a balance between the precision of sharp corners and the friendliness of fully rounded elements. It maintains a serious, institutional character while appearing modern. Small components like tags and badges use the `rounded-lg` (0.5rem) setting to distinguish them from structural containers.

## Components

- **Buttons:** Primary buttons are solid #0F4C81 with white Manrope Medium text. Secondary buttons use a ghost style with a 1px border. All buttons have a 4px corner radius.
- **Data Cards:** The core of the system. These use a 1px border with a "header-bar" style, where the top 4px of the card can be color-coded based on resume score or category.
- **Chips/Badges:** Small, low-contrast pills (e.g., #E8F0FE background with #0F4C81 text) used for skills, tags, and keywords.
- **Input Fields:** Minimalist design with a 1px border. Focus states use a 2px #536DFE border with no outer glow.
- **Analysis Progress:** Linear bars rather than circular loaders to fit the horizontal flow of the dashboard.
- **Data Grids:** High-density tables with subtle zebra striping (#FBFCFD) and "sticky" headers and first columns for complex resume comparisons.