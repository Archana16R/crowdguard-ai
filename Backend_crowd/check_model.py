from tensorflow.keras.models import load_model

# LSTM MODEL
lstm_model = load_model(
    "lstm_model.h5",
    compile=False
)

print("LSTM INPUT SHAPE:")
print(lstm_model.input_shape)

# PANIC MODEL
panic_model = load_model(
    r"C:\Users\Darshan\Downloads\model_epoch_50_1.keras",
    compile=False
)

print("PANIC MODEL INPUT SHAPE:")
print(panic_model.input_shape)