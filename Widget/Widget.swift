//
//  Widget.swift
//  Widget
//
//  Created by Bryce Bostwick on 5/9/25.
//

import WidgetKit
import SwiftUI

struct WidgetEntryView : View {

    var entry: Provider.Entry
    @Environment(\.widgetFamily) var widgetFamily

    var size: CGFloat {
        switch widgetFamily {
        case .systemSmall: return 170
        default: return 364
        }
    }

    var body: some View {
        ZStack {
            AnimatedFrameView(config: entry.animationType.config, size: size)
            if entry.animationType == .abby {
                AbbyDecorationsOverlay()
            }
        }
    }
}

// MARK: - Abby Background & Decorations

private let abbyDeepIndigo = Color(red: 0x1A/255, green: 0x10/255, blue: 0x40/255)
private let abbyWarmPlum   = Color(red: 0x2D/255, green: 0x1B/255, blue: 0x4E/255)
private let abbyDuskRose   = Color(red: 0x4A/255, green: 0x20/255, blue: 0x40/255)

private let abbyGolden = Color(red: 0xE8/255, green: 0xB8/255, blue: 0x4E/255)
private let abbyCoral  = Color(red: 0xE8/255, green: 0x83/255, blue: 0x9C/255)
private let abbyTeal   = Color(red: 0x7E/255, green: 0xC8/255, blue: 0xE3/255)

/// Gradient background for containerBackground
struct AbbyBackgroundView: View {
    var body: some View {
        LinearGradient(
            colors: [abbyDeepIndigo, abbyWarmPlum, abbyDuskRose],
            startPoint: .top,
            endPoint: .bottom
        )
    }
}

/// Bubbles and sparkles overlaid on top of the animation
struct AbbyDecorationsOverlay: View {
    var body: some View {
        GeometryReader { geo in
            let w = geo.size.width
            let h = geo.size.height

            ZStack {
                // Bubbles — positioned at edges, on top of the opaque font background
                Circle()
                    .fill(abbyGolden.opacity(0.12))
                    .frame(width: w * 0.35, height: w * 0.35)
                    .offset(x: -w * 0.35, y: -h * 0.30)

                Circle()
                    .fill(abbyCoral.opacity(0.12))
                    .frame(width: w * 0.25, height: w * 0.25)
                    .offset(x: w * 0.38, y: h * 0.35)

                Circle()
                    .fill(abbyTeal.opacity(0.12))
                    .frame(width: w * 0.20, height: w * 0.20)
                    .offset(x: w * 0.30, y: -h * 0.38)

            }
        }
        .allowsHitTesting(false)
    }
}

/**
 Shows a looping animation driven by custom SVG-in-OpenType color fonts.

 Uses N custom fonts — each font contains every Nth frame of the animation.
 A blink-mask font reveals each timer in sequence, creating smooth frame cycling.

 The fonts are used in timers stacked on top of each other — the blinking font
 reveals each timer in sequence. Two stacks (first/second half) handle the
 2-second blink cycle for seamless looping.
 */
struct AnimatedFrameView: View {

    let config: AnimationConfig
    let size: CGFloat

    var body: some View {

        let referenceDate = Date() - 60
        let frameCount = config.frameCount
        let frameDuration = config.frameDuration
        let fontPrefix = config.fontPrefix

        ZStack {

            // First stack of frames (always on-screen, sometimes blocked by second stack)
            ZStack {

                // First frame is always visible as the default/fallback
                Text(referenceDate + 1, style: .timer)
                    .font(Font.custom("\(fontPrefix)0-Regular", size: size))
                    .centerLastCharacer(size: size)

                // Remaining first-half frames, each revealed one frameDuration after the last
                ForEach(1 ..< (frameCount / 2), id: \.self) { i in
                    Text(referenceDate + 1 + frameDuration * CGFloat(i), style: .timer)
                        .font(Font.custom("\(fontPrefix)\(i)-Regular", size: size))
                        .centerLastCharacer(size: size)
                        .mask(
                            SimpleBlinkingView(blinkOffset: CGFloat(-i) * frameDuration)
                                .frame(width: size, height: size)
                        )
                }
            }

            // Second stack (visible half the time), handles the second half of the blink cycle
            ZStack {

                ForEach((frameCount / 2) ..< frameCount, id: \.self) { i in
                    Text(referenceDate + 1 + frameDuration * CGFloat(i), style: .timer)
                        .font(Font.custom("\(fontPrefix)\(i)-Regular", size: size))
                        .centerLastCharacer(size: size)
                        .mask(
                            SimpleBlinkingView(blinkOffset: CGFloat(-i) * frameDuration)
                                .frame(width: size, height: size)
                        )
                }
            }
            .mask(
                SimpleBlinkingView(blinkOffset: 1)
                    .frame(width: size, height: size)
            )
        }
    }
}

/**
 A simple blinking view — uses a timer with a custom font to blink on for a second,
 then off for a second, repeating infinitely
 */
struct SimpleBlinkingView: View {

    static let referenceDate = Date() - 60
    var blinkOffset: TimeInterval

    init(blinkOffset: TimeInterval) {
        self.blinkOffset = blinkOffset
    }

    var body: some View {
        GeometryReader { geometry in
            let maxSize = max(
                geometry.size.width,
                geometry.size.height
            )

            Text(Self.referenceDate - blinkOffset, style: .timer)
                .font(Font.custom("Custom-Regular", size: maxSize))
                .centerLastCharacer(size: maxSize, isInGeometryReader: true)
        }
        .clipped()
    }

}

extension Text {

    /**
     Small extension on `Text` to do three things:
     1) Set a predictable frame size (reserve enough room to
       always show 9 digits of a timer; this makes the rest easier)
     2) Give the last character of the timer a predictable position
       by using a trailing alignment (so that the last character is always
       at the end of the frame, rather than being pushed around depending
       on how many minutes / hours digits are visible)
     3) Shift the entire timer so that the last character is now in the center of the view
     */
    func centerLastCharacer(size: CGFloat, isInGeometryReader: Bool = false) -> some View {
        self
            .frame(width: size * 9, height: size)
            .multilineTextAlignment(.trailing)
            .offset(x: -size * (isInGeometryReader ? 8 : 4))
    }


}

#Preview(as: .systemSmall) {
    AnimatedWidget()
} timeline: {
    AnimatedWidgetEntry()
}

#Preview(as: .systemLarge) {
    AnimatedWidget()
} timeline: {
    AnimatedWidgetEntry()
}
