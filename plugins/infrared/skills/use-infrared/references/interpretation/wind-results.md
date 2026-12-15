# Wind results

## Wind speed

Each cell gives wind speed in m/s near pedestrian height for one
incoming wind. Check the [direction](../analyses/01-wind-speed.md).
For example, 270° means wind from the west. Use the
[wind display scale](grid-conventions.md#plot-bounds-fix-them-for-each-analysis).
Keep missing cells separate from zero wind.

## Pedestrian wind comfort

Read the name for each valid code `i` from `result.legend[i]`.
The legend lists only the classes present in that result. The same
code can mean a different class in another run. Match the names
before you compare maps.

Report the share of the area in each class. Keep the criterion and
weather record fixed. A season gives classes for that season only.

## Safety layer

Check `result.safety` separately. A comfortable cell can fail the
safety check. Read [the safety layer](../analyses/02-pedestrian-wind-comfort.md#safety-layer)
for the classes and the criteria that provide them.
