// Simple WAV Recorder for Browser
// Records audio as WAV format (compatible with Whisper without ffmpeg)

class WavRecorder {
    constructor(sampleRate = 16000) {
        this.sampleRate = sampleRate;
        this.audioContext = null;
        this.mediaStream = null;
        this.processor = null;
        this.audioChunks = [];
    }

    async start() {
        try {
            // Get microphone access
            this.mediaStream = await navigator.mediaDevices.getUserMedia({ audio: true });

            // Create audio context
            this.audioContext = new (window.AudioContext || window.webkitAudioContext)({
                sampleRate: this.sampleRate
            });

            // Create source from stream
            const source = this.audioContext.createMediaStreamSource(this.mediaStream);

            // Create script processor
            const bufferSize = 4096;
            this.processor = this.audioContext.createScriptProcessor(bufferSize, 1, 1);

            // Reset chunks
            this.audioChunks = [];

            // Process audio
            this.processor.onaudioprocess = (e) => {
                const inputData = e.inputBuffer.getChannelData(0);
                this.audioChunks.push(new Float32Array(inputData));
            };

            // Connect nodes
            source.connect(this.processor);
            this.processor.connect(this.audioContext.destination);

            return true;
        } catch (error) {
            console.error('Error starting recording:', error);
            return false;
        }
    }

    stop() {
        // Stop all tracks
        if (this.mediaStream) {
            this.mediaStream.getTracks().forEach(track => track.stop());
        }

        // Disconnect processor
        if (this.processor) {
            this.processor.disconnect();
        }

        // Close audio context
        if (this.audioContext) {
            this.audioContext.close();
        }

        // Get the WAV blob
        return this.getWavBlob();
    }

    getWavBlob() {
        // Combine all chunks
        let totalLength = 0;
        this.audioChunks.forEach(chunk => {
            totalLength += chunk.length;
        });

        const audioData = new Float32Array(totalLength);
        let offset = 0;
        this.audioChunks.forEach(chunk => {
            audioData.set(chunk, offset);
            offset += chunk.length;
        });

        // Convert to 16-bit PCM
        const pcmData = this.floatTo16BitPCM(audioData);

        // Create WAV file
        const wavBuffer = this.createWavFile(pcmData);

        // Return as blob
        return new Blob([wavBuffer], { type: 'audio/wav' });
    }

    floatTo16BitPCM(float32Array) {
        const int16Array = new Int16Array(float32Array.length);
        for (let i = 0; i < float32Array.length; i++) {
            const s = Math.max(-1, Math.min(1, float32Array[i]));
            int16Array[i] = s < 0 ? s * 0x8000 : s * 0x7FFF;
        }
        return int16Array;
    }

    createWavFile(audioData) {
        const buffer = new ArrayBuffer(44 + audioData.length * 2);
        const view = new DataView(buffer);

        // WAV header
        const writeString = (offset, string) => {
            for (let i = 0; i < string.length; i++) {
                view.setUint8(offset + i, string.charCodeAt(i));
            }
        };

        writeString(0, 'RIFF');
        view.setUint32(4, 36 + audioData.length * 2, true);
        writeString(8, 'WAVE');
        writeString(12, 'fmt ');
        view.setUint32(16, 16, true); // fmt chunk size
        view.setUint16(20, 1, true); // PCM format
        view.setUint16(22, 1, true); // mono
        view.setUint32(24, this.sampleRate, true);
        view.setUint32(28, this.sampleRate * 2, true); // byte rate
        view.setUint16(32, 2, true); // block align
        view.setUint16(34, 16, true); // bits per sample
        writeString(36, 'data');
        view.setUint32(40, audioData.length * 2, true);

        // Write PCM data
        let offset = 44;
        for (let i = 0; i < audioData.length; i++) {
            view.setInt16(offset, audioData[i], true);
            offset += 2;
        }

        return buffer;
    }
}
