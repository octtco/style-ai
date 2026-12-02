import Foundation

// MARK: - User Preferences

enum StyleGoal: String, CaseIterable, Identifiable, Codable {
    case fresher = "更清爽"
    case mature = "更成熟"
    case atmospheric = "更有氛围"
    case aiRecommend = "让 AI 推荐"

    var id: String { rawValue }

    var iconName: String {
        switch self {
        case .fresher: return "sparkles"
        case .mature: return "briefcase"
        case .atmospheric: return "sun.haze"
        case .aiRecommend: return "wand.and.stars"
        }
    }
}

// MARK: - Backend API Responses

struct HealthResponse: Codable {
    let ok: Bool
    let configured: Bool
    let imageGenerationEnabled: Bool
    let mockVision: Bool

    enum CodingKeys: String, CodingKey {
        case ok
        case configured
        case imageGenerationEnabled = "image_generation_enabled"
        case mockVision = "mock_vision"
    }
}

struct CreateJobResponse: Codable {
    let jobId: String
    let status: String

    enum CodingKeys: String, CodingKey {
        case jobId = "job_id"
        case status
    }
}

struct JobStatusResponse: Codable {
    let id: String
    let status: String
    let progress: Int?
    let stage: String?
    let error: String?
}

struct DeleteResponse: Codable {
    let ok: Bool
    let deleted: String
}

// MARK: - Style Profile & Plans

struct StyleResult: Codable, Identifiable, Equatable {
    let id: String
    let status: String?
    let goal: String?
    let strength: Int?
    let createdAt: Int?
    let completedAt: Int?
    let isDemo: Bool?
    let imageGenerationEnabled: Bool?
    let profile: StyleProfile
    let plans: [StylePlan]

    enum CodingKeys: String, CodingKey {
        case id
        case status
        case goal
        case strength
        case createdAt = "created_at"
        case completedAt = "completed_at"
        case isDemo = "is_demo"
        case imageGenerationEnabled = "image_generation_enabled"
        case profile
        case plans
    }

    var isDemoResult: Bool {
        isDemo == true || id == "demo-preview"
    }
}

struct StyleProfile: Codable, Equatable {
    let face: FaceProfile
    let features: FeatureProfile
    let hair: HairProfile
    let photoQuality: PhotoQuality
    let limitations: [String]?

    enum CodingKeys: String, CodingKey {
        case face
        case features
        case hair
        case photoQuality = "photo_quality"
        case limitations
    }
}

struct FaceProfile: Codable, Equatable {
    let shape: String?
    let jawPresence: String?
    let cheekbonePresence: String?

    enum CodingKeys: String, CodingKey {
        case shape
        case jawPresence = "jaw_presence"
        case cheekbonePresence = "cheekbone_presence"
    }
}

struct FeatureProfile: Codable, Equatable {
    let visualWeight: String?
    let contrast: String?
    let softness: String?
    let browPresence: String?
    let eyePresence: String?

    enum CodingKeys: String, CodingKey {
        case visualWeight = "visual_weight"
        case contrast
        case softness
        case browPresence = "brow_presence"
        case eyePresence = "eye_presence"
    }
}

struct HairProfile: Codable, Equatable {
    let density: String?
    let texture: String?
    let length: String?
    let currentStyle: String?

    enum CodingKeys: String, CodingKey {
        case density
        case texture
        case length
        case currentStyle = "current_style"
    }
}

struct PhotoQuality: Codable, Equatable {
    let lighting: String?
    let angle: String?
    let confidence: Double?
}

struct StylePlan: Codable, Identifiable, Equatable {
    let styleId: String
    let name: String
    let position: String
    let score: Double
    let components: StyleComponents
    let keywords: [String]
    let reason: String
    let imageUrl: String?
    let imageNote: String?

    var id: String { styleId }

    enum CodingKeys: String, CodingKey {
        case styleId = "style_id"
        case name
        case position
        case score
        case components
        case keywords
        case reason
        case imageUrl = "image_url"
        case imageNote = "image_note"
    }

    var scorePercent: Int {
        Int((score * 100).rounded())
    }
}

struct StyleComponents: Codable, Equatable {
    let hairstyle: String?
    let hairColor: String?
    let eyewear: String?
    let outfit: String?

    enum CodingKeys: String, CodingKey {
        case hairstyle
        case hairColor = "hair_color"
        case eyewear
        case outfit
    }
}

// MARK: - Local History

struct HistoryRecord: Codable, Identifiable, Equatable {
    let id: String
    let savedAt: Date
    let primaryStyleName: String
    let goal: String
    let strength: Int
    let thumbnailData: Data?
    let result: StyleResult
}

// MARK: - Palette Swatch

struct PaletteSwatch: Identifiable, Hashable {
    var id: String { "\(name)-\(hex)" }
    let name: String
    let hex: String
}
