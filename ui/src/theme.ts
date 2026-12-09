import {
  Accordion,
  Badge,
  Card,
  colorsTuple,
  createTheme,
  defaultVariantColorsResolver,
  Drawer,
  Menu,
  Modal,
  Popover,
  Select,
  TagsInput,
  Tooltip,
  type VariantColorsResolver,
} from "@mantine/core";

// The CSS variables of these colours are set to SGON roles in brand/mantine.css, which follow the theme;
// the tuples are only the paper values Mantine needs for its own calculations.
const ROLE_COLORS = {
  ink: "#0e0f12",
  idle: "#8f98a3",
  signal: "#cba344",
  read: "#2b7a8c",
  accent: "#665375",
  ok: "#1b6b46",
  warn: "#895217",
  danger: "#a3301c",
} as const;

// A filled role takes its own text colour (ink on gold, paper on ink), not Mantine's fixed white.
const variantColorResolver: VariantColorsResolver = (input) => {
  const resolved = defaultVariantColorsResolver(input);
  const color = input.color ?? input.theme.primaryColor;
  if (input.variant === "filled" && color in ROLE_COLORS) {
    return { ...resolved, color: `var(--mantine-color-${color}-contrast)` };
  }
  return resolved;
};

// SGON motion uses only Morse durations (SG-M1): a dash for small overlays, a word for full panels.
const DASH_MS = 180;
const WORD_MS = 420;
const dash = { transitionProps: { duration: DASH_MS } };
const listDash = { comboboxProps: dash };

export const theme = createTheme({
  respectReducedMotion: true,
  colors: Object.fromEntries(Object.entries(ROLE_COLORS).map(([name, hex]) => [name, colorsTuple(hex)])),
  primaryColor: "ink",
  primaryShade: 6,
  variantColorResolver,
  fontFamily: "var(--font-body)",
  fontFamilyMonospace: "var(--font-code)",
  headings: {
    fontFamily: "var(--font-display)",
    fontWeight: "700",
    sizes: {
      h1: { fontSize: "24px", lineHeight: "32px" },
      h2: { fontSize: "22px", lineHeight: "28px" },
      h3: { fontSize: "18px", lineHeight: "24px" },
      h4: { fontSize: "16px", lineHeight: "24px" },
      h5: { fontSize: "14px", lineHeight: "20px" },
      h6: { fontSize: "12px", lineHeight: "16px" },
    },
  },
  radius: { xs: "1px", sm: "2px", md: "2px", lg: "3px", xl: "3px" },
  defaultRadius: "sm",
  shadows: { xs: "none", sm: "none", md: "none", lg: "none", xl: "none" },
  components: {
    Badge: Badge.extend({ defaultProps: { radius: "xs" } }),
    Card: Card.extend({ defaultProps: { withBorder: true, padding: "lg" } }),
    Tooltip: Tooltip.extend({ defaultProps: { withArrow: true, openDelay: DASH_MS, multiline: true, maw: 420, ...dash } }),
    Accordion: Accordion.extend({ defaultProps: { transitionDuration: DASH_MS } }),
    Popover: Popover.extend({ defaultProps: dash }),
    Menu: Menu.extend({ defaultProps: dash }),
    Select: Select.extend({ defaultProps: listDash }),
    TagsInput: TagsInput.extend({ defaultProps: listDash }),
    Modal: Modal.extend({ defaultProps: { transitionProps: { duration: WORD_MS } } }),
    Drawer: Drawer.extend({ defaultProps: { transitionProps: { duration: WORD_MS } } }),
  },
});
