import pandas as pd
import os

"""
@ 쿼리는 반드시 table 포멧이어야 가능하고 쿼리 대상 컬럼은 반드시 data_column로 지정되어 있어야 함
@ 쿼리를 이용하면 전체 데이터프레임을 불러오지 않고, 조건에 맞는 부분만 필터링해서 가져오는 기능이다!
@ 예시 : df = pd.read_hdf('data.h5', key='stocks', where='symbol == "AAPL"')
@ 만약 format 을 'table' 로 설정하면 무조건 data_columns 를 True 또는 리스트로 지정을 해줘야함! (즉, 데이터프레임 형태로 저장하는 경우 무조건 쿼리 기능을 사용가능하게 해야함!)
@ 따라서 데이터 가져오고 데이터 타입 전처리가 필요(query 가능하게 하나의 열 객체의 type 을 다 맞춰줄 필요가 있음) 
@ (데이터 보다보면 어떤 row 는 float, 어떤 row 는 int, 어떤 row 는 N/A 또는 -- 처럼 문자 형태로 섞여 있으면 HDF5 테이블 저장할 때 쿼리 사용이 힘드니깐 무조건 각 열마다 데이터 타입을 맞춰주는 전처리 프로세스가 필요! 
@ 발생할 수 있는 다른 예외들에 대해서도 한 번 생각해보면 
- 날짜/시간 관련 오류 (HDF5 는 기본적으로 timezone 은 저장할 수 없음)
- Column 이름 충돌 
- 너무 긴 문자열/객체 
- nan 이 포함된 인덱스 
@ financial statement quarterly 에서 acy 같이 filingDate 순서가 안 맞는 경우 어떻게 처리할지 생각해봐야됨
@ 데이터는 최대한 유실 없이 그대로 가져온 다음 저장하기 전에 (1) 숫자형으로 바꿀 수 있는 컬럼들 바꿔주고 (2) 각 컬럼 타입에 맞게 메모리 최적화 진행 후 저장하는 방식으로 진행하면됨! (데이터 가져오면서 종목별로 최적화 하는 방법도 생각해봤는데 그렇게 하면 유실 가능성이 존재해 패스)
@ 데이터가 string 을 많이 포함하고 있으면 용량이 커 모든 종목을 한번에 처리하는데 오버클럭이 발생할 수 있으므로 이런 데이터들은 나눠서 해줘야돼!
@ store.remove(key) 는 해당 키 하위에 생성된 모든 /meta/...구조를 포함해서 삭제함!! 
"""

class HDF5StoreManager:
    def __init__(self, filepath, format='table', data_columns=True,
                 complevel=9, complib='blosc'):
        self.filepath = filepath
        if not os.path.exists(filepath):
            print(f"📂 Creating new file: {filepath}")
            # 빈 파일 생성 
            with pd.HDFStore(filepath, mode='w') as store:
                pass
        
        self.filepath = filepath 
        self.format = format # 'fixed' 또는 'table' (쿼리는 'table' 형식만 지원)
        self.data_columns = data_columns # True 또는 열 리스트, 쿼리 가능한 열 지정
        self.complevel = complevel # 압축 수준 (0-9) (숫자가 높을수록 압축률이 좋지만 저장/읽기 속도는 느림)
        self.complib = complib # 압축 알고리즘 ('blosc', 'zlib', 등) (blosc 가 가장 빠르고 고성능 )
            
    def change_column_type(self, df, exclude_columns=None):
        """
        object 타입 컬럼에 문자열, 숫자, NaN 등이 섞여 있으면 HDFStore.put() 시 직렬화 에러 발생할 수 있음!
        이를 방지하기 위해 숫자로 변환 가능한 object 컬럼은 numeric value로, 아닌 경우는 문자열(object)로 변환해주는 함수! 
        [object 컬럼]  
            └─> 숫자 변환 시도 (가능하면 float64)
                └─> 대부분 NaN? → 문자열로 되돌림
                └─> 아니면 float64 유지
        """
        if exclude_columns is None:
            exclude_columns = []
        df = df.copy()
        for col in df.select_dtypes(include=['object']).columns: # object 타입 컬럼만 골라서 반복
            if col in exclude_columns: # 변환 제외할 컬럼은 제외하기
                print(f"⏭️ Column '{col}' skipped (excluded)")
                continue
            try:
                original = df[col].copy()  # 원본 값 보존 (원하면 제거 가능)

                df[col] = pd.to_numeric(df[col], errors='coerce') # 숫자로 변환시도 (숫자는 그대로 숫자로 변환되고 --, None 같은 경우 errors='coerce' 옵션으로 NaN 으로 변환)
                na_ratio = df[col].isna().sum() / len(df[col])

                if na_ratio > 0.95: # 만약 변환한 결과의 95% 이상이 NaN 라면 이 컬럼은 사실상 숫자 컬럼이 아님! 
                    df[col] = original.astype(str) # 따라서 원래 값들을 문자열로 강제 변환 
                    print(f"🔁 Column '{col}': too many NaNs after numeric conversion ({na_ratio:.1%}) → converted to string")
                else: # object 컬럼중 numeric value 로 변환 가능해서 변환된 경우
                    print(f"✅ Column '{col}': converted to numeric value (NaN ratio: {na_ratio:.1%})") 

            except Exception as e:
                df[col] = df[col].astype(str) # 숫자 변환 자체가 에러를 내면 그냥 문자열로 안전하게 처리 
                print(f"❌ Column '{col}': error during conversion → fallback to string ({e})")

        return df
    
    def optimize_dataframe(self, df: pd.DataFrame, exclude_columns=None) -> pd.DataFrame:
        """
        메모리 최적화를 위해 다음 처리 진행:
        1. NaN 비율이 99% 이상인 컬럼은 제거
        2. int 컬럼: 가능한 가장 작은 정수형(int8/int16/int32/...)으로 다운캐스트
        3. float 컬럼: 무조건 float32로 다운캐스트 (float64는 소수점 15~17자리까지의 정밀도를 가지는데 우리가 처리하는 데이터는 이 정도의 정밀도는 필요 없기 때문)
        4. 최적화 전/후 메모리 사용량 비교 출력
        # format='table' + data_columns=True 의 조합에서 PyTables 가 쿼리 가능한 인덱스를 만들기 위해 특정 컬럼을 메타 노드로 분리해서 관리함
        # 이 때 모든 컬럼이 meta 노드가 생성되는건 아니고 컬럼 타입, 컬럼 내 데이터 특성, PyTables 가 처리하기에 복잡한 구조인 경우만 쿼리 가능한 메타 정보로 따로 저장됨 
        # (컬럼이 object, category 혹은 매우 큰 string 인 경우 해당 컬럼은 meta node 로 분리되서 /meta/... 키로 생성됨)
        # 그래서 최적화 과정에서 카테고리값으로의 변환은 X  
        """
            
        if exclude_columns is None:
            exclude_columns = []
        df = df.copy()
        before_mem = df.memory_usage(deep=True).sum() / 1024**2  # MB 기준
        print(f"📦 Before optimization: {before_mem:.2f} MB")
        
        drop_cols = []

        for col in df.columns:
            if col in exclude_columns:
                print(f"⏭️ Column '{col}' optimization skipped (excluded)")
                continue
            
            series = df[col]
            col_dtype = series.dtype

            # 1. NaN 비율 체크 → 컬럼 삭제
            na_ratio = series.isna().sum() / len(series)
            if na_ratio > 0.99:
                print(f"🗑️ Column '{col}' dropped (NaN ratio: {na_ratio:.1%})")
                drop_cols.append(col)
                continue

            # 2. int → 가장 작은 정수형으로
            elif pd.api.types.is_integer_dtype(col_dtype):
                df[col] = pd.to_numeric(series, downcast='integer')
                print(f"🔽 Column '{col}' downcasted to integer type ({df[col].dtype})")

            # 3. float → 무조건 float32
            elif pd.api.types.is_float_dtype(col_dtype):
                df[col] = series.astype('float32')
                print(f"🔽 Column '{col}' forcibly casted to float32")

        # 삭제 대상 컬럼 제거
        if drop_cols:
            df = df.drop(columns=drop_cols)

        after_mem = df.memory_usage(deep=True).sum() / 1024**2
        reduction = before_mem - after_mem
        print(f"✅ After optimization: {after_mem:.2f} MB (↓ {reduction:.2f} MB, {reduction / before_mem * 100:.1f}%)")

        return df

    def list_keys(self):
        """파일 내 저장된 모든 key 반환"""
        try:
            with pd.HDFStore(self.filepath, mode='r') as store:
                return store.keys()
        except Exception as e:
            print(f"❌ Error listing keys: {e}")
            return []

    def read(self, key, where=None):
        """
        특정 key의 데이터 불러오기
        :param key: 불러올 데이터의 키
        :param where: 쿼리 조건 (예: 'symbol == "AAPL"')
        """
        try:
            with pd.HDFStore(self.filepath, mode='r') as store:
                if key in store:
                    if where:
                        print(f"✅ Loaded with query: {key}, where={where}")
                        return store.select(key, where=where)
                    else:
                        print(f"✅ Loaded: {key}")
                        return store[key]
                else:
                    print(f"❌ Key '{key}' not found.")
                    return None
        except Exception as e:
            print(f"❌ Error reading {key}: {e}")
            return None
        
    def write(self, key, df, overwrite=True, exclude_columns=None):
        """
        데이터 저장 (덮어쓰기 포함) (에러 발생 시 object 컬럼 정제 후 재시도)
        :param key: HDF5 파일 내에서의 경로(이름)
        :param df: 저장할 데이터프레임
        :param overwrite: 기존 키가 있을 경우 덮어쓸지 여부
        """
        try:
            with pd.HDFStore(self.filepath, mode='a') as store:
                if key in store and not overwrite:
                    print(f"⚠️ Key '{key}' already exists. Use overwrite=True to replace.")
                    return False

                # 🔁 저장하기 전에 데이터 정제 및 최적화 진행 (정제를 먼저 하고 최적화를 진행해줘야됨! 그래야 숫자로 변환 가능한 것들이 바뀌고 메모리 최적화가 이루어짐)
                df = self.change_column_type(df, exclude_columns=exclude_columns)
                df = self.optimize_dataframe(df, exclude_columns=exclude_columns)

                store.put(
                    key, 
                    df,
                    format=self.format,
                    data_columns=self.data_columns,
                    complevel=self.complevel,
                    complib=self.complib
                )
                print(f"💾 Saved: {key} (rows: {len(df)}, format: {self.format})")
                return True

        except Exception as e:
            print(f"❌ Error writing {key}: {e}")
            return False

    def delete(self, key):
        """특정 key 삭제"""
        try:
            with pd.HDFStore(self.filepath, mode='a') as store:
                if key in store:
                    store.remove(key) # 메타 데이터까지 삭제 
                    print(f"🗑️ Deleted: {key}")
                else:
                    print(f"❌ Key '{key}' does not exist.")
                    return False 
        except Exception as e:
            print(f"❌ Error deleting {key}: {e}")
            return False 

    def update(self, key, modify_func, backup=True):
        """
        지정한 key의 데이터를 불러와 수정하고 다시 저장
        :param key: 수정할 key
        :param modify_func: DataFrame을 받아 수정된 DataFrame을 반환하는 함수
        :param backup: True일 경우 업데이트 전 데이터를 별도의 백업 파일(.h5)에 저장
        # modify_func 는 df 를 인수로 받고 df 를 리턴해줘야함
        # format='table'을 사용하면 기존 키에 데이터를 다시 저장할 때 기존에 저장되어 있던 PyTables 의 스키마가 영향을 미쳐 컬럼 순서, 데이터 타입, 인덱스 구조가 바뀐다면 에러 발생할 수 있음 따라서 기존 스키마를 삭제하고 새로운 데이터로 저장하기 
        """
        try:
            with pd.HDFStore(self.filepath, mode='a') as store:
                if key not in store:
                    print(f"❌ Cannot update: key '{key}' not found.")
                    return False 
                
                # 기존 데이터 로드 및 수정
                df = store[key]
                print(f"🛠️ Loaded for update: {key}, shape: {df.shape}")
                
                if backup:
                    backup_filename = os.path.splitext(self.filepath)[0] + "_backup.h5"
                    with pd.HDFStore(backup_filename, mode='a') as backup_store:
                        backup_store.put(
                            key,
                            df.copy(),
                            format=self.format,
                            data_columns=self.data_columns,
                            complevel=self.complevel,
                            complib=self.complib
                        )
                
                # 데이터프레임 업데이트
                df_updated = modify_func(df)

                # 기존 데이터 및 스키마 제거 (스키마 까지 제거해줘야 새로운 데이터 저장/접근 시 에러 발생 가능성이 낮음! 그래서 메타 데이터까지 제거하는 remove 사용 권장 (del 보다))
                store.remove(key)

                # 새로운 데이터 저장
                store.put(
                    key,
                    df_updated,
                    format=self.format,
                    data_columns=self.data_columns,
                    complevel=self.complevel,
                    complib=self.complib
                )
                print(f"✅ Updated and saved: {key}, new shape: {df_updated.shape}")
                return True
        except Exception as e:
            print(f"❌ Error updating {key}: {e}")
            return False
            
    def rename_key(self, old_key, new_key):
        """
        키 이름 변경
        :param old_key: 기존 키 이름
        :param new_key: 새 키 이름
        :param kwargs: write 메서드에 전달할 추가 파라미터
        """
        try:
            with pd.HDFStore(self.filepath, mode='a') as store:
                if old_key not in store:
                    print(f"❌ {old_key} not found")
                    return False
                
                if new_key in store:
                    print(f"⚠️ Destination key '{new_key}' already exists.")
                    return False
                
                # 원본 데이터 및 메타데이터 로드
                df = store[old_key]
                    
                # 새 키로 저장
                store.put(
                    new_key,
                    df,
                    format=self.format,
                    data_columns=self.data_columns,
                    complevel=self.complevel,
                    complib=self.complib
                )
                
                # 기존 키 삭제 
                store.remove(old_key)
                print(f"🔁 Renamed: {old_key} → {new_key}")
                return True
            
        except Exception as e:
            print(f"❌ Error renaming {old_key} to {new_key}: {e}")
            return False
        
    def get_info(self, key=None):
        """
        파일 또는 특정 키에 대한 정보 반환
        :param key: 정보를 확인할 키 (None이면 전체 파일 정보)
        """
        try:
            with pd.HDFStore(self.filepath, mode='r') as store:
                if key is None:
                    # 전체 파일 정보
                    info = {
                        'keys': store.keys(),
                        'file_size': os.path.getsize(self.filepath) / (1024 * 1024),  # MB
                        'total_rows': sum(store.get_storer(k).nrows for k in store.keys())
                    }
                    print(f"📊 File: {self.filepath}")
                    print(f"   Size: {info['file_size']:.2f} MB")
                    print(f"   Keys: {len(info['keys'])}")
                    print(f"   Total rows: {info['total_rows']}")
                    return info
                
                elif key in store:
                    # 특정 키 정보
                    storer = store.get_storer(key)
                    info = {
                        'rows': storer.nrows,
                        'data_columns': getattr(storer, 'data_columns', None),
                        'shape': store[key].shape
                    }
                    print(f"📊 Key: {key}")
                    print(f"   Shape: {info['shape']}")
                    print(f"   Data columns: {info['data_columns']}")
                    return info
                else:
                    print(f"❌ Key '{key}' not found.")
                    return None
        except Exception as e:
            print(f"❌ Error getting info: {e}")
            return None