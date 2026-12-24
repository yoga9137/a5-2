"""checks/에서 상위 폴더의 모듈을 불러오기 위한 경로 설정."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
