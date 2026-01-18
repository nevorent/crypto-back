from pydantic import BaseModel


class PKIOptions(BaseModel):
    key_size: int = 2048
    public_exponent: int = 65537
    key_password: str = None

    class Config:
        from_attributes = True


class PKIResponse(BaseModel):
    private_key: str
    certificate: str

    class Config:
        from_attributes = True