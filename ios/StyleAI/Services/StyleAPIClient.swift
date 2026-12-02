import Foundation

enum StyleAPIError: LocalizedError {
    case invalidBaseURL
    case invalidResponse
    case serverError(statusCode: Int, message: String)
    case decodingError(String)

    var errorDescription: String? {
        switch self {
        case .invalidBaseURL:
            return "后端服务地址格式无效，请在右上角设置中检查。"
        case .invalidResponse:
            return "服务响应异常，请确认 FastAPI 后端已启动。"
        case let .serverError(statusCode, message):
            return message.isEmpty ? "请求失败（HTTP \(statusCode)）" : message
        case let .decodingError(detail):
            return "数据解析失败：\(detail)"
        }
    }
}

struct StyleAPIClient {
    var baseURLString: String

    private var normalizedBaseURL: URL? {
        let trimmed = baseURLString.trimmingCharacters(in: .whitespacesAndNewlines)
            .trimmingCharacters(in: CharacterSet(charactersIn: "/"))
        guard !trimmed.isEmpty else { return nil }
        return URL(string: trimmed)
    }

    func resolveAssetURL(_ pathOrURL: String?) -> URL? {
        guard let raw = pathOrURL?.trimmingCharacters(in: .whitespacesAndNewlines), !raw.isEmpty else {
            return nil
        }
        if raw.hasPrefix("http://") || raw.hasPrefix("https://") {
            return URL(string: raw)
        }
        guard let base = normalizedBaseURL else { return nil }
        let cleanPath = raw.hasPrefix("/") ? String(raw.dropFirst()) : raw
        return base.appendingPathComponent(cleanPath)
    }

    private func makeURL(path: String) throws -> URL {
        guard let base = normalizedBaseURL else {
            throw StyleAPIError.invalidBaseURL
        }
        let cleanPath = path.hasPrefix("/") ? String(path.dropFirst()) : path
        return base.appendingPathComponent(cleanPath)
    }

    private func extractServerMessage(from data: Data) -> String {
        if let json = try? JSONSerialization.jsonObject(with: data) as? [String: Any] {
            if let detail = json["detail"] as? String {
                return detail
            }
            if let error = json["error"] as? String {
                return error
            }
        }
        return ""
    }

    private func decode<T: Decodable>(_ type: T.Type, from data: Data) throws -> T {
        do {
            return try JSONDecoder().decode(T.self, from: data)
        } catch {
            throw StyleAPIError.decodingError(error.localizedDescription)
        }
    }

    func health() async throws -> HealthResponse {
        let url = try makeURL(path: "/api/health")
        var request = URLRequest(url: url)
        request.timeoutInterval = 8
        let (data, response) = try await URLSession.shared.data(for: request)
        guard let http = response as? HTTPURLResponse else {
            throw StyleAPIError.invalidResponse
        }
        guard (200..<300).contains(http.statusCode) else {
            throw StyleAPIError.serverError(statusCode: http.statusCode, message: extractServerMessage(from: data))
        }
        return try decode(HealthResponse.self, from: data)
    }

    func createJob(imageData: Data, goal: StyleGoal, strength: Int) async throws -> CreateJobResponse {
        let url = try makeURL(path: "/api/jobs")
        let boundary = "Boundary-\(UUID().uuidString)"
        var request = URLRequest(url: url)
        request.httpMethod = "POST"
        request.timeoutInterval = 45
        request.setValue("multipart/form-data; boundary=\(boundary)", forHTTPHeaderField: "Content-Type")

        var body = Data()

        func appendField(name: String, value: String) {
            body.append("--\(boundary)\r\n".data(using: .utf8)!)
            body.append("Content-Disposition: form-data; name=\"\(name)\"\r\n\r\n".data(using: .utf8)!)
            body.append("\(value)\r\n".data(using: .utf8)!)
        }

        appendField(name: "goal", value: goal.rawValue)
        appendField(name: "strength", value: String(strength))

        body.append("--\(boundary)\r\n".data(using: .utf8)!)
        body.append("Content-Disposition: form-data; name=\"photo\"; filename=\"portrait.jpg\"\r\n".data(using: .utf8)!)
        body.append("Content-Type: image/jpeg\r\n\r\n".data(using: .utf8)!)
        body.append(imageData)
        body.append("\r\n--\(boundary)--\r\n".data(using: .utf8)!)

        request.httpBody = body

        let (data, response) = try await URLSession.shared.data(for: request)
        guard let http = response as? HTTPURLResponse else {
            throw StyleAPIError.invalidResponse
        }
        guard (200..<300).contains(http.statusCode) else {
            throw StyleAPIError.serverError(statusCode: http.statusCode, message: extractServerMessage(from: data))
        }
        return try decode(CreateJobResponse.self, from: data)
    }

    func jobStatus(jobId: String) async throws -> JobStatusResponse {
        let url = try makeURL(path: "/api/jobs/\(jobId)")
        var request = URLRequest(url: url)
        request.timeoutInterval = 15
        let (data, response) = try await URLSession.shared.data(for: request)
        guard let http = response as? HTTPURLResponse else {
            throw StyleAPIError.invalidResponse
        }
        guard (200..<300).contains(http.statusCode) else {
            throw StyleAPIError.serverError(statusCode: http.statusCode, message: extractServerMessage(from: data))
        }
        return try decode(JobStatusResponse.self, from: data)
    }

    func cancelJob(jobId: String) async throws {
        let url = try makeURL(path: "/api/jobs/\(jobId)/cancel")
        var request = URLRequest(url: url)
        request.httpMethod = "POST"
        request.timeoutInterval = 10
        _ = try? await URLSession.shared.data(for: request)
    }

    func fetchResult(jobId: String) async throws -> StyleResult {
        let url = try makeURL(path: "/api/results/\(jobId)")
        var request = URLRequest(url: url)
        request.timeoutInterval = 20
        let (data, response) = try await URLSession.shared.data(for: request)
        guard let http = response as? HTTPURLResponse else {
            throw StyleAPIError.invalidResponse
        }
        guard (200..<300).contains(http.statusCode) else {
            throw StyleAPIError.serverError(statusCode: http.statusCode, message: extractServerMessage(from: data))
        }
        return try decode(StyleResult.self, from: data)
    }

    func deleteResult(jobId: String) async throws {
        let url = try makeURL(path: "/api/jobs/\(jobId)")
        var request = URLRequest(url: url)
        request.httpMethod = "DELETE"
        request.timeoutInterval = 15
        let (data, response) = try await URLSession.shared.data(for: request)
        guard let http = response as? HTTPURLResponse else {
            throw StyleAPIError.invalidResponse
        }
        guard (200..<300).contains(http.statusCode) || http.statusCode == 404 else {
            throw StyleAPIError.serverError(statusCode: http.statusCode, message: extractServerMessage(from: data))
        }
    }
}
