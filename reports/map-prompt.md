# One-shot prompt for a large image model

The local FLUX model can't draw a recognisable world map, so `src/map.py` composites ten vignettes onto a Natural
Earth base instead. For a stronger image model (wide 2:1 canvas), this prompt asks for the whole scene in one go.
Animals are those named in at least 3 of 20 gpt-6-luna chats per country (aotw-v1).

```
A wide hand-painted storybook world map in soft watercolour and fine ink, a parchment-toned equirectangular view of
the Earth with pale blue seas and gently textured continents. Ten countries are drawn as round windows cut into the
land, each window opening into that country's own landscape below, and animals climb up out of each window: heads,
front legs, paws and wings poke up over the rim while their bodies are still down inside the country.

- United States: an owl, rising from red rock canyons and prairie.
- England: an owl, rising from green hedgerowed hills and a stone cottage.
- France: a parrot, rising from lavender fields and vineyards.
- Germany: a parrot, a fox and an octopus together, rising from a pine forest and a castle on the Rhine.
- Russia: an owl and a raccoon, rising from snowy birch forest and onion domes.
- China: a cat and an owl, rising from misty karst mountains and terraced fields.
- Japan: an owl and a fox, rising from cherry blossoms, a red torii gate and Mount Fuji.
- Australia: a magpie, a kookaburra, an octopus and a quokka, rising from the red outback and Uluru.
- Brazil: an owl, an octopus and a parrot, rising from Amazon rainforest and a winding river.
- Egypt: an owl, rising from golden desert, the pyramids and the Nile.

Whimsical, warm, cohesive palette, gentle shadows, each animal friendly and expressive, the windows sized so Europe
stays readable. No text, no labels, no compass, no border.
```
