# Lecture 4: Why Moisture Seals and Battery Aging Decide Whether an Implant Lasts Ten Years

> **Illustration:** `docs/sd-kit/illustrations/course_06_titanium_mri_seal.jpg`
> **Core Principle:** Warm, salty body fluid attacks every adhesive seam and metal feedthrough continuously; even microscopic moisture ingress corrodes circuits years before the silicon itself wears out.

## Deep Five-Whys Analysis From First Principles

- **Why 1 — Why do implanted electronics fail in the body much faster than on a dry lab bench?** Human tissue is a warm 37 °C salt solution that slowly penetrates polymers and accelerates corrosion wherever two dissimilar metals meet under voltage.
- **Why 2 — Why do medical implants rely on laser-welded titanium cans and ceramic feedthroughs?** Titanium and medical ceramics block moisture permeation far better than plastics while keeping leak rates below measurable helium-test ceilings.
- **Why 3 — Why does battery charging frequency shorten total implant lifespan?** Every recharge cycle slightly reduces lithium-ion capacity; charging too often pushes battery health below 78% before the target replacement year, forcing an extra surgery.
- **Why 4 — Why must every implant also pass MRI heating checks?** Strong hospital MRI radio waves can turn long metal leads into antennas that heat electrode tips dangerously unless lead geometry and impedance are verified.
- **Why 5 — What engineering rule follows from this?** Verify packaging shelf life, battery capacity decay over target years, and MRI tip heating together before freezing mechanical enclosures.

## Hard Engineering Limit and Fail-Closed Verification Rule

Verified limit: Packaging sterilization shelf life must meet target storage years, end-of-life battery state of health must remain >= 78%, and MRI tip heating must stay <= 2.0 °C.

## Plain Definitions for Every Term Used in This Lecture
- **MRI:** Magnetic resonance imaging — a hospital scanner using strong magnets and radio waves that can dangerously heat metal implants if they are not tested.
