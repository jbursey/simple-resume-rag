
from ollama import Client
from qdrant_client import QdrantClient, models
import uuid
import hashlib
from dataclasses import dataclass

@dataclass(slots=True)
class ResumeChunk:
    chunk_idx: int
    lines: list[str] #lines

@dataclass(slots=True)
class ResumeChunks:    
    resume_hash: str
    chunks: list[ResumeChunk]

class IngestionWorker:

    _RESUME_BACKEND = "./resume-backend.txt"
    _RESUME_FRONTEND = "./resume-frontend.txt"
    _RESUME_DATAINFRA = "./resume-datainfra.txt"
    _RESUME_FULLSTACK = "./resume-fullstack.txt"

    _INGESTION_CHUNK_LINE_COUNT = 15
    _INGESTION_CHUNK_LINE_OVERLAP_COUNT = 5

    def __init__(self):
        self.ollama_client = Client(host = "http://local-container-ollama:11434")
        self.qdrant_client = QdrantClient(url="http://local-container-qdrant")
        if not self.qdrant_client.collection_exists("resumes"):
            self.qdrant_client.create_collection(collection_name="resumes", 
                                                 vectors_config=models.VectorParams(size=768, distance=models.Distance.COSINE)
                                                 )

        info = self.qdrant_client.get_collection(collection_name="resumes")
        print("Collection Config: ", info.config)



    def run(self):
        print("Running")        

        self._process_and_store_resume(self._RESUME_BACKEND)
        self._process_and_store_resume(self._RESUME_FRONTEND)
        self._process_and_store_resume(self._RESUME_DATAINFRA)
        self._process_and_store_resume(self._RESUME_FULLSTACK)


    def _process_and_store_resume(self, resume_path : str):
        print("Processing: ", resume_path)
        resume_chunks = list[ResumeChunk]

        lines = self._read_resume_lines(resume_path)
        chunks = self._convert_resume_to_chunks(lines)

        resume_chunks = self._build_resume_chunks(resume_path, chunks)        

        for chunk in resume_chunks.chunks:            
            # ollama get embeddings                        
            chunk_str = ""
            for line in chunk.lines:
                chunk_str += line
            result = self.ollama_client.embed(model="nomic-embed-text", input=chunk_str)

            point = models.PointStruct(
                id=self._get_uuid(resume_path, chunk.chunk_idx), #make this a deterministic hash alter
                vector=result.embeddings[0],
                payload={
                    "text": chunk_str,
                    "chunk_index": chunk.chunk_idx,
                    "resume_name": resume_path
                }
            )

            self.qdrant_client.upsert(collection_name="resumes", points=[point], wait=True)

            print("")
            print("......Done!")

    def _get_uuid(self, resume_path : str, chunk_idx : int):
        print("Trying to hash", resume_path, chunk_idx)
        return uuid.uuid5(uuid.NAMESPACE_OID, resume_path + str(chunk_idx))        

    def _build_resume_chunks(self, resume_path : str, chunks : list[list[str]]) -> ResumeChunks:
        resume_chunks = []
        idx = 0
        for lines in chunks:
            resume_chunks.append(ResumeChunk(chunk_idx=idx, lines=lines))
            idx = idx+1
        return ResumeChunks(resume_hash=self._hash_resume_name(resume_path), chunks=resume_chunks)

    def _hash_resume_name(self, resume_path: str) -> str:
        return hashlib.sha256(resume_path.encode()).hexdigest()


    def _read_resume_lines(self, resume_path : str) -> list[str]:
        lines = []
        with open(resume_path, mode="r", encoding="utf-8") as file:
            for line in file:
                lines.append(line)

        return lines

    def _convert_resume_to_chunks(self, lines : list[str]) -> list[list[str]]:
        current_index = 0
        length = len(lines)       
        chunks = []         
        while(current_index < length):
            chunk = []
            for i in range(current_index, current_index+self._INGESTION_CHUNK_LINE_COUNT):
                if i >= length:
                    print(f"End of process at index {i}")
                    break                
                chunk.append(lines[i])

            chunks.append(chunk)
            current_index = current_index + (self._INGESTION_CHUNK_LINE_COUNT - self._INGESTION_CHUNK_LINE_OVERLAP_COUNT)            

        for chunk in chunks:
            print("==========")
            print("")
            for line in chunk:
                print("Line: ", line)

            print("")
            print("==========")       

        return chunks     
            


    
        

def main():
    print("Hello Ingestion Worker")
    worker = IngestionWorker()
    worker.run()

if __name__=="__main__":
    main()