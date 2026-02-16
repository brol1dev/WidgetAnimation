//
//  AnimationConfig.swift
//  WidgetAnimation
//

import Foundation

struct AnimationConfig {
    let fontPrefix: String
    let frameCount: Int
    let fps: Int

    var frameDuration: CGFloat { 1.0 / CGFloat(fps) }

    static let cat = AnimationConfig(fontPrefix: "CatFont", frameCount: 16, fps: 8)
    static let abby = AnimationConfig(fontPrefix: "AbbyFont", frameCount: 24, fps: 12)
}
