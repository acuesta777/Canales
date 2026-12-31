import Foundation
import Vision
// Uso: leer_letreros img1 img2 …  →  una línea por imagen: ruta<TAB>x,y,ancho,alto,texto<TAB>…   (0 a 1, desde arriba a la izquierda)
for ruta in CommandLine.arguments.dropFirst() {
    autoreleasepool {
        let pedido = VNRecognizeTextRequest()
        pedido.recognitionLanguages = ["es-ES", "en-US"]
        do { try VNImageRequestHandler(url: URL(fileURLWithPath: ruta)).perform([pedido]) } catch { FileHandle.standardError.write("\(ruta): \(error)\n".data(using: .utf8)!); exit(1) }
        let partes = (pedido.results ?? []).compactMap { r -> String? in
            guard let t = r.topCandidates(1).first?.string else { return nil }
            let b = r.boundingBox
            return String(format: "%.3f,%.3f,%.3f,%.3f,", b.minX, 1 - b.maxY, b.width, b.height) + t.replacingOccurrences(of: "\t", with: " ")
        }
        print(([ruta] + partes).joined(separator: "\t"))
    }
}
