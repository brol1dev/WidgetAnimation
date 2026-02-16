//
//  WidgetSetup.swift
//  WidgetAnimation
//
//  Created by Bryce Pauken on 5/10/25.
//

import AppIntents
import SwiftUI
import WidgetKit

enum AnimationType: String, AppEnum {
    case cat
    case abby

    static var typeDisplayRepresentation = TypeDisplayRepresentation(name: "Animation")

    static var caseDisplayRepresentations: [AnimationType: DisplayRepresentation] = [
        .cat: "Cat",
        .abby: "Abby",
    ]

    var config: AnimationConfig {
        switch self {
        case .cat: return .cat
        case .abby: return .abby
        }
    }
}

struct SelectAnimationIntent: WidgetConfigurationIntent {
    static var title: LocalizedStringResource = "Select Animation"
    static var description = IntentDescription("Choose which animation to display")

    @Parameter(title: "Animation", default: .cat)
    var animationType: AnimationType
}

struct AnimatedWidgetEntry: TimelineEntry {

    var date: Date
    var animationType: AnimationType

    init(date: Date = Date(), animationType: AnimationType = .cat) {
        self.date = date
        self.animationType = animationType
    }

}

struct Provider: AppIntentTimelineProvider {
    func placeholder(in context: Context) -> AnimatedWidgetEntry {
        AnimatedWidgetEntry()
    }

    func snapshot(for configuration: SelectAnimationIntent, in context: Context) async -> AnimatedWidgetEntry {
        AnimatedWidgetEntry(animationType: configuration.animationType)
    }

    func timeline(for configuration: SelectAnimationIntent, in context: Context) async -> Timeline<AnimatedWidgetEntry> {
        Timeline(entries: [AnimatedWidgetEntry(animationType: configuration.animationType)], policy: .never)
    }
}

struct AnimatedWidget: Widget {
    let kind: String = "Widget"

    var body: some WidgetConfiguration {
        AppIntentConfiguration(kind: kind, intent: SelectAnimationIntent.self, provider: Provider()) { entry in
            if #available(iOS 17.0, *) {
                WidgetEntryView(entry: entry)
                    .containerBackground(for: .widget) {
                        if entry.animationType == .abby {
                            AbbyBackgroundView()
                        } else {
                            Color.clear
                        }
                    }
            } else {
                WidgetEntryView(entry: entry)
                    .padding()
                    .background()
            }
        }
        .configurationDisplayName("Animated Widget")
        .description("A widget with animated characters.")
        .supportedFamilies([.systemSmall, .systemLarge])
    }
}
