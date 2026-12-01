import SwiftUI
import Testing
@testable import OrivDesign

/// Locks the scale: changing a value changes every Oriv app, so it must be a deliberate edit here.
@Suite struct TokenTests {
    @Test func spacing() {
        #expect([OrivSpacing.xxs, OrivSpacing.xs, OrivSpacing.small, OrivSpacing.medium, OrivSpacing.large,
                 OrivSpacing.larger, OrivSpacing.xl, OrivSpacing.xxl] == [2, 4, 8, 12, 16, 20, 24, 32])
    }

    @Test func radius() {
        #expect([OrivRadius.badge, OrivRadius.control, OrivRadius.tile, OrivRadius.panel, OrivRadius.card,
                 OrivRadius.thumbnail] == [6, 8, 10, 12, 14, 18])
    }

    @Test func outline() {
        #expect([OrivOutline.hairline, OrivOutline.enhanced, OrivOutline.focus, OrivOutline.focusInset] == [0.5, 1.5, 2, 4])
    }

    @Test func motion() {
        #expect(OrivMotion.quick == .easeOut(duration: 0.10))
        #expect(OrivMotion.standard == .easeInOut(duration: 0.20))
        #expect(OrivMotion.navigate == .spring(response: 0.38, dampingFraction: 0.9))
        #expect(OrivMotion.reduced == .easeInOut(duration: 0.18))
        #expect(OrivMotion.navigation(reduceMotion: true) == OrivMotion.reduced)
        #expect(OrivMotion.navigation(reduceMotion: false) == OrivMotion.navigate)
    }

    #if os(macOS)
    @Test func macType() {
        #expect(OrivType.body == .system(size: 13))
        #expect(OrivType.detail == .system(size: 12))
        #expect(OrivType.caption == .system(size: 11))
        #expect(OrivType.title == .system(size: 15, weight: .semibold))
        #expect(OrivType.windowTitle == .system(size: 17, weight: .semibold))
        #expect(OrivType.headline == .system(size: 13, weight: .semibold))
        #expect(OrivType.bodyEmphasized == .system(size: 13, weight: .medium))
        #expect(OrivType.sectionLabel == .system(size: 11, weight: .semibold))
        #expect(OrivType.badge == .system(size: 10, weight: .medium))
    }
    #endif
}
