function luminance(color: string) {
  const channels = color.match(/[\da-f]{2}/gi);
  if (channels?.length !== 3)
    throw new Error(`Expected a six-digit hex color, received ${color}`);
  const [red, green, blue] = channels.map((channel) => {
    const srgb = Number.parseInt(channel, 16) / 255;
    return srgb <= 0.04045 ? srgb / 12.92 : ((srgb + 0.055) / 1.055) ** 2.4;
  });
  return 0.2126 * red + 0.7152 * green + 0.0722 * blue;
}

export function contrast(foreground: string, background: string) {
  const luminances = [luminance(foreground), luminance(background)];
  return (Math.max(...luminances) + 0.05) / (Math.min(...luminances) + 0.05);
}
