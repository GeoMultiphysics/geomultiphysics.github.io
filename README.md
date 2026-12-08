# GeoMultiphysics website

Source of **https://geomultiphysics.github.io/**, the website of GeoMultiphysics: a family of
Darcy–Brinkman–Biot solvers built on OpenFOAM, for two-phase flow, heat, solute and radionuclide
transport and deformation in multiscale porous media. The solvers are developed in the
[Environmental and Energy Geotechnics (EMERGE) Group](https://sites.google.com/view/xjzheng/home)
at the School of Civil and Environmental Engineering, Nanyang Technological University, Singapore.

The source code of the published base solver is at
[xiaojinz/hybridBiotThermalInterFoam](https://github.com/xiaojinz/hybridBiotThermalInterFoam).
This repository holds only the website.

## How the site is built

Plain HTML, one stylesheet and one small optional script. There is no build step: GitHub Pages
serves the files as they are (`.nojekyll` turns Jekyll off). Nothing is loaded from another host,
and all links between pages are relative.

```
index.html, solvers.html, theory.html, simulations.html, code.html, publications.html, 404.html
assets/css/style.css     all styles
assets/js/main.js        theme toggle, mobile menu, copy buttons
assets/fonts/            Lato (woff2) and its licence
assets/img/              icons, link-preview image, mechanism animations (SVG)
assets/sim/              result animations (MP4 with a JPG poster each)
tools/                   scripts that write some of the files above
```

The header and footer are repeated in every page; a change to them goes into all seven.

## Preview locally

```
python -m http.server 8766
```

and open http://localhost:8766.

## Tools

| Script | Does | Needs |
|---|---|---|
| `tools/make_math.py` | Turns the LaTeX in each `data-tex` attribute into MathML (`python tools/make_math.py theory.html`) | pandoc |
| `tools/make_mechanism.py` | Draws the two self-animating mechanism sketches in `assets/img/mech-*.svg` | Python only |
| `tools/make_video.py` | Builds a small web animation and its poster from source clips | PyAV, OpenCV |
| `tools/make_preview.py` | Zips the site so it opens from a folder on another computer | Python only |
| `tools/og-image.html` | Source of `assets/img/og-image.png`; the steps are in the file | a browser |

## Licences and trade marks

The Lato font files are under the SIL Open Font License (`assets/fonts/OFL.txt`).
OpenFOAM is a registered trade mark of OpenCFD Limited, producer and distributor of the OpenFOAM
software via www.openfoam.com. This site is not approved or endorsed by OpenCFD Limited.
