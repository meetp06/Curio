---
name: Bushido Paper
colors:
  surface: '#fff8f6'
  surface-dim: '#fbd1c4'
  surface-bright: '#fff8f6'
  surface-container-lowest: '#ffffff'
  surface-container-low: '#fff1ed'
  surface-container: '#ffe9e3'
  surface-container-high: '#ffe2da'
  surface-container-highest: '#ffdbd0'
  on-surface: '#2c160e'
  on-surface-variant: '#474740'
  inverse-surface: '#442a22'
  inverse-on-surface: '#ffede8'
  outline: '#78776f'
  outline-variant: '#c9c6bd'
  surface-tint: '#5f5f58'
  primary: '#5f5f58'
  on-primary: '#ffffff'
  primary-container: '#f4f1e8'
  on-primary-container: '#6f6d66'
  inverse-primary: '#c9c6be'
  secondary: '#4c56af'
  on-secondary: '#ffffff'
  secondary-container: '#959efd'
  on-secondary-container: '#27308a'
  tertiary: '#ba1a20'
  on-tertiary: '#ffffff'
  tertiary-container: '#ffedeb'
  on-tertiary-container: '#cf2c2d'
  error: '#ba1a1a'
  on-error: '#ffffff'
  error-container: '#ffdad6'
  on-error-container: '#93000a'
  primary-fixed: '#e5e2da'
  primary-fixed-dim: '#c9c6be'
  on-primary-fixed: '#1c1c17'
  on-primary-fixed-variant: '#474741'
  secondary-fixed: '#e0e0ff'
  secondary-fixed-dim: '#bdc2ff'
  on-secondary-fixed: '#000767'
  on-secondary-fixed-variant: '#343d96'
  tertiary-fixed: '#ffdad6'
  tertiary-fixed-dim: '#ffb3ac'
  on-tertiary-fixed: '#410003'
  on-tertiary-fixed-variant: '#930010'
  background: '#fff8f6'
  on-background: '#2c160e'
  surface-variant: '#ffdbd0'
typography:
  display-lg:
    fontFamily: Bricolage Grotesque
    fontSize: 48px
    fontWeight: '800'
    lineHeight: 56px
    letterSpacing: -0.02em
  display-lg-mobile:
    fontFamily: Bricolage Grotesque
    fontSize: 36px
    fontWeight: '800'
    lineHeight: 42px
    letterSpacing: -0.02em
  headline-md:
    fontFamily: Bricolage Grotesque
    fontSize: 24px
    fontWeight: '700'
    lineHeight: 32px
  headline-sm:
    fontFamily: Bricolage Grotesque
    fontSize: 20px
    fontWeight: '700'
    lineHeight: 28px
  body-lg:
    fontFamily: Bricolage Grotesque
    fontSize: 18px
    fontWeight: '400'
    lineHeight: 28px
  body-md:
    fontFamily: Bricolage Grotesque
    fontSize: 16px
    fontWeight: '400'
    lineHeight: 24px
  label-md:
    fontFamily: Bricolage Grotesque
    fontSize: 14px
    fontWeight: '600'
    lineHeight: 20px
    letterSpacing: 0.05em
spacing:
  unit: 4px
  xs: 4px
  sm: 8px
  md: 16px
  lg: 24px
  xl: 48px
  gutter: 20px
  margin-mobile: 16px
  margin-desktop: 64px
---

## Brand & Style
The design system is built upon the physical philosophy of "Digital Origami"—a 3D papercraft aesthetic that bridges traditional Japanese craftsmanship with modern interface design. The brand personality is disciplined, tactile, and artistic, evoking the precision of a samurai’s blade and the deliberate patience of paper folding.

The style utilizes a **Tactile / Skeuomorphic** approach characterized by:
- **Physical Construction:** UI elements do not "exist" as pixels; they are "constructed" as layered cardstock.
- **Angular Geometry:** Sharp, diagonal folds and hard-edged clippings replace soft curves, mirroring the precision of origami.
- **Depth Storytelling:** The interface uses multiple Z-axis planes to create a "shadowbox" effect, where background elements feel physically distant from foreground controls.
- **Texture:** A subtle, matte fiber grain is applied to all surfaces to eliminate digital smoothness.

## Colors
The palette is derived from traditional Japanese pigments and raw materials. 

- **Primary (Washi Cream):** The foundational surface color. It represents raw, unbleached handmade paper. It should be used for the majority of background surfaces.
- **Secondary (Katsu-iro Navy):** A deep, powerful blue used for structural elements, headers, and representing "fluid" components like waves or data streams.
- **Accent (Shu-aka Crimson):** Used sparingly for "Hero" actions, status indicators, or symbolic elements like the rising sun. It commands immediate visual attention.
- **Detail (Sumi Wood):** A grounded brown used for borders, divider lines that mimic woodblock prints, and secondary text.

## Typography
This design system employs **Bricolage Grotesque** for all levels of the hierarchy. Its quirky, humanist construction complements the "hand-cut" nature of the UI.

- **Display & Headlines:** Use high weights (700-800) to mimic heavy ink stamps or woodblock carvings.
- **Body Text:** Set with generous line heights to ensure legibility against textured paper backgrounds.
- **Labels:** Utilize uppercase styling and increased tracking to provide a rhythmic, systematic feel to navigation and small metadata.

## Layout & Spacing
The layout follows a **Fluid Shadowbox** model. Elements are positioned within a 12-column grid on desktop, but their vertical relationship is governed by "layering" rather than just standard stacking.

- **The Fold Line:** Use 45-degree diagonal breaks in section transitions to simulate folded paper edges.
- **Margins:** Large outer margins (64px+) on desktop create a "framed" art-piece feel.
- **Responsibility:** On mobile, the grid collapses to a single column, but the depth (shadows) increases slightly to ensure distinct layers remain visible on smaller screens.

## Elevation & Depth
Elevation is the core identifier of this design system. We use **Ambient Shadows** and **Tonal Layers** to simulate physical paper weight.

- **Base Layer (Level 0):** The primary paper surface (#F4F1E8).
- **Raised Elements (Level 1):** Subtle 2px offset shadows with 4px blur, used for secondary cards and buttons.
- **Floating Elements (Level 2):** 8px offset shadows with 12px blur, used for active modals or "Hero" components.
- **Shadow Quality:** Shadows should not be pure black. Use a tinted shadow (e.g., #5D4037 at 15% opacity) to maintain the warmth of the paper.
- **Fold Creases:** Use a 1px inner highlight on the "upward" edge and a 1px inner shadow on the "downward" edge to simulate a physical fold.

## Shapes
The shape language is strictly **Sharp (0px)**. 

To maintain the origami aesthetic:
- **Strictly No Radii:** Every corner must be a sharp 90 or 45-degree angle.
- **The "Nicked" Corner:** For buttons and cards, consider a "clipped corner" (a 45-degree cut-off) to simulate hand-clipped cardstock.
- **Irregularity:** Decorative elements (like waves or suns) should be composed of polygons rather than smooth circles or splines.

## Components
- **Buttons:** Styled as thick "tabs" of paper. The "Default" state is level 1 elevation. The "Hover" state increases elevation to level 2. The "Active" (Pressed) state removes the shadow entirely and shifts the element 2px down/right to simulate the paper being pushed flat against the table.
- **Cards:** Large surfaces with "Sumi Wood" (#5D4037) borders (1px) to mimic framed paintings.
- **Input Fields:** Inset "cut-outs" in the paper. Use an inner shadow (top/left) to make the field appear as if it sits *below* the main paper surface.
- **Chips:** Small, angular hexagonal shapes. Use Navy for active states and Crimson for alerts.
- **Lists:** Separated by "crease lines"—horizontal dividers that use a subtle gradient to look like a fold in the paper rather than a drawn line.
- **Imagery & Motifs:** All icons and illustrations must follow the "layered" approach. A Samurai icon should be composed of distinct, overlapping vector shapes with individual shadows, never a flat silhouette.
- **Motion:** Transitions should use a "Step" timing function (e.g., steps(5)) to create a low-frame-rate, stop-motion animation style.