use std::ffi::{c_char, c_void, CStr};

#[cfg_attr(windows, link(name = "TeeBISQL", kind = "raw-dylib"))]
#[cfg_attr(not(windows), link(name = "TeeBISQL"))]
unsafe extern "C" {
    fn teebi_open() -> *mut c_void;
    fn teebi_query(db: *mut c_void, sql: *const c_char) -> *mut c_char;
    fn teebi_error(db: *mut c_void) -> *const c_char;
    fn teebi_free(result: *mut c_void);
    fn teebi_close(db: *mut c_void);
}

fn main() -> Result<(), String> {
    let sql = c"SELECT SUM(Amount) AS total FROM 'sales.csv'";
    unsafe {
        let db = teebi_open();
        if db.is_null() { return Err("Cannot open TeeBI".into()); }
        let result = teebi_query(db, sql.as_ptr());
        let output = if result.is_null() {
            Err(CStr::from_ptr(teebi_error(db)).to_string_lossy().into_owned())
        } else {
            let text = CStr::from_ptr(result).to_string_lossy().into_owned();
            teebi_free(result.cast());
            Ok(text)
        };
        teebi_close(db);
        println!("{}", output?);
    }
    Ok(())
}
