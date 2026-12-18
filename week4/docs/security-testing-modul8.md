# Laporan Pengujian Keamanan Modul 8

| ID | Endpoint / role | Harapan | Aktual | PASS/FAIL |
|----|-----------------|---------|--------|-----------|
| A01 | POST /enrollments / STUDENT (diri sendiri) | 201 | 201 | PASS |
| A02 | POST /enrollments / STUDENT (atas nama orang lain) | 403 | 403 | PASS |
| A03 | POST /enrollments / STUDENT (duplikat) | 409 | 409 | PASS |
| B01 | GET /lessons/{id} / STUDENT peserta | 200 | 200 | PASS |
| B02 | GET /lessons/{id} / STUDENT bukan peserta | 403 | 403 | PASS |
| B04 | POST /lessons / LECTURER pemilik | 201 | 201 | PASS |
| C01 | GET /assignments/{id} / STUDENT peserta | 200 | 200 | PASS |
| C03 | POST /assignments / STUDENT | 403 | 403 | PASS |
| C06 | PATCH /assignments/{id} (pindah, sudah ada Submission) | 409 | 409 | PASS |
| D01 | POST /submissions / STUDENT peserta | 201 | 201 | PASS |
| D02 | POST /submissions / STUDENT dengan grade 0 | 403 | 403 | PASS |
| D07 | PATCH /submissions/{id} / LECTURER pengampu (grade 90) | 200 | 200 | PASS |

## Checklist
- [x] JWT pada empat fitur
- [x] Filter daftar sebelum limit
- [x] Pemeriksaan Course asal dan tujuan
- [x] Grade hanya oleh dosen pengampu atau ADMIN
- [x] Mahasiswa tidak dapat merevisi setelah dinilai
- [x] System check dan test suite lulus