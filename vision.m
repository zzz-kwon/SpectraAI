// Local OCR for printed peak lists. The normalized PNG arrives on stdin.
#import <Foundation/Foundation.h>
#import <Vision/Vision.h>

int main(void) {
    @autoreleasepool {
        NSData *image = [[NSFileHandle fileHandleWithStandardInput] readDataToEndOfFile];
        VNRecognizeTextRequest *request = [VNRecognizeTextRequest new];
        request.recognitionLevel = VNRequestTextRecognitionLevelAccurate;
        request.usesLanguageCorrection = NO;
        request.recognitionLanguages = @[@"zh-Hans", @"en-US"];
        request.minimumTextHeight = 0.003;
        VNImageRequestHandler *reader = [[VNImageRequestHandler alloc] initWithData:image options:@{}];
        if (![reader performRequests:@[request] error:nil]) return 1;
        NSMutableArray *results = [NSMutableArray new];
        for (VNRecognizedTextObservation *item in request.results) {
            VNRecognizedText *text = [[item topCandidates:1] firstObject];
            if (!text) continue;
            CGRect r = item.boundingBox;
            [results addObject:@[text.string, @(CGRectGetMinX(r)), @(1-CGRectGetMidY(r)), @(r.size.height)]];
        }
        [[NSFileHandle fileHandleWithStandardOutput] writeData:
            [NSJSONSerialization dataWithJSONObject:results options:0 error:nil]];
    }
    return 0;
}
