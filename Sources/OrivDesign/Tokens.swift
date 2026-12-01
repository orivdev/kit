import SwiftUI

// The Oriv design scale shared by every Oriv app. Values here were identical in Oriv Browser
// and Oriv Pulse when they moved into the kit (see docs/baseline.md). Anything only one app
// uses (layout sizes, colours, materials) stays in that app.

/// Spacing between and around elements, in points.
public enum OrivSpacing {
    public static let xxs: CGFloat = 2
    public static let xs: CGFloat = 4
    public static let small: CGFloat = 8
    public static let medium: CGFloat = 12
    public static let large: CGFloat = 16
    public static let larger: CGFloat = 20
    public static let xl: CGFloat = 24
    public static let xxl: CGFloat = 32
}

/// Corner radii, smallest to largest.
public enum OrivRadius {
    public static let badge: CGFloat = 6
    public static let control: CGFloat = 8
    public static let tile: CGFloat = 10
    public static let panel: CGFloat = 12
    public static let card: CGFloat = 14
    public static let thumbnail: CGFloat = 18
}

/// Text styles. On the Mac they're fixed sizes matching macOS controls; on iPhone and iPad they
/// follow Dynamic Type.
public enum OrivType {
    #if os(macOS)
    public static let body: Font = .system(size: 13)
    public static let detail: Font = .system(size: 12)
    public static let caption: Font = .system(size: 11)
    public static let title: Font = .system(size: 15, weight: .semibold)
    public static let windowTitle: Font = .system(size: 17, weight: .semibold)
    public static let headline: Font = .system(size: 13, weight: .semibold)
    public static let bodyEmphasized: Font = .system(size: 13, weight: .medium)
    public static let sectionLabel: Font = .system(size: 11, weight: .semibold)
    public static let badge: Font = .system(size: 10, weight: .medium)
    #else
    public static let body: Font = .body
    public static let detail: Font = .footnote
    public static let caption: Font = .caption
    public static let title: Font = .headline
    public static let windowTitle: Font = .title3.weight(.semibold)
    public static let headline: Font = .subheadline.weight(.semibold)
    public static let bodyEmphasized: Font = .body.weight(.medium)
    public static let sectionLabel: Font = .footnote.weight(.semibold)
    public static let badge: Font = .caption2.weight(.medium)
    #endif
}

/// Stroke widths for borders and focus rings.
public enum OrivOutline {
    public static let hairline: CGFloat = 0.5
    /// Borders when Increase Contrast is on.
    public static let enhanced: CGFloat = 1.5
    public static let focus: CGFloat = 2
    public static let focusInset: CGFloat = 4
}

/// Animation timings. Oriv Browser's values; Oriv Pulse moved to them in 1.1.
public enum OrivMotion {
    /// Small state changes, such as a hover or a selection.
    public static let quick = Animation.easeOut(duration: 0.10)
    /// Something appearing, disappearing or changing size.
    public static let standard = Animation.easeInOut(duration: 0.20)
    /// Moving between places, or a panel or notice sliding in.
    public static let navigate = Animation.spring(response: 0.38, dampingFraction: 0.9)
    /// What replaces movement when Reduce Motion is on: a short cross-fade.
    public static let reduced = Animation.easeInOut(duration: 0.18)

    public static func navigation(reduceMotion: Bool) -> Animation { reduceMotion ? reduced : navigate }
}
